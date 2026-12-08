-- ============================================================================
-- NoteApp MVP - PostgreSQL 14+ DDL (Revision 4, aligned with SRS v1.2)
-- Aligned strictly with SRS v1.2 Section 7 (11 entities, no extra tables/columns)
-- Tech Stack: FastAPI + SQLAlchemy 2 (Async) + Alembic + PostgreSQL 14+ (UUID) + Vue.js
-- Notes:
--   - SRS v1.2 is the fixed source of requirements. This file is the single
--     source of truth for the physical schema (CHECKs, partial indexes, DEFERRABLE).
--   - FR-008 password recovery is stateless (no extra table).
--   - Ownership isolation (NFR-010) is enforced in the Service layer on user_id.
--   - Numeric limits (items, images, labels, versions) are enforced in the
--     Service layer under the locks listed in the design document (section 4.9).
-- Revision 2 changes (audit 2026-12-07):
--   removed note_labels.user_id + composite FKs, uq_notes_id_user, uq_labels_id_user;
--   removed note_versions.editor_session_id + partial unique index;
--   removed pending_file_deletions; notes.sort_order has no DEFAULT;
--   added btrim and content-pair CHECKs; collation-independent search function;
--   id tie-breakers on note_images and search indexes.
-- Revision 3 (review B-01): comment only - strict reuse detection, no grace window.
-- Revision 4 (second review): exact 24-hour expires_at (DEFAULT + CHECK) on
--   pending_registrations and contact_change_requests; refresh-token expiry
--   checked after the session lock (comment); mime_type comes from magic bytes.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Search normalization (BR-022): Arabic ي/ك -> Persian ی/ک + English lowercase.
-- COLLATE "C" makes lower() independent of the database locale, so the function
-- is truly IMMUTABLE and safe for expression indexes (Persian has no letter case).
CREATE OR REPLACE FUNCTION normalize_persian_search(input_text TEXT)
RETURNS TEXT
LANGUAGE SQL
IMMUTABLE
PARALLEL SAFE
AS $$
    SELECT lower(replace(replace(COALESCE(input_text, ''), 'ي', 'ی'), 'ك', 'ک') COLLATE "C");
$$;

-- ============================================================================
-- 1. users (Active Accounts)
-- email and phone_e164 are non-partial UNIQUE constraints; contact mutations
-- (FR-010/011 final step, FR-012) lock users FOR UPDATE, all other user-level
-- mutexes use FOR NO KEY UPDATE.
-- ============================================================================
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(50) NOT NULL,
    email VARCHAR(255) NULL UNIQUE,
    phone_e164 VARCHAR(16) NULL UNIQUE,
    password_hash TEXT NOT NULL,
    avatar_url TEXT NULL, -- Private internal storage key (NOT a public URL)
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_users_name_trimmed_len
        CHECK (name = btrim(name) AND char_length(name) BETWEEN 2 AND 50),
    CONSTRAINT chk_users_email_normalized
        CHECK (email IS NULL OR (email = lower(btrim(email)) AND char_length(email) > 0)),
    CONSTRAINT chk_users_phone_e164_iran
        CHECK (phone_e164 IS NULL OR phone_e164 ~ '^\+989[0-9]{9}$'),
    CONSTRAINT chk_users_at_least_one_contact
        CHECK (email IS NOT NULL OR phone_e164 IS NOT NULL),
    CONSTRAINT chk_users_status
        CHECK (status IN ('ACTIVE'))
);

-- ============================================================================
-- 2. pending_registrations (24-Hour Temporary Registrations)
-- UNIQUE(contact_type, contact_value) is non-partial: the Service deletes an
-- expired row for the same contact inside the same transaction before INSERT
-- (FR-001, FR-033 "check on lookup").
-- ============================================================================
CREATE TABLE pending_registrations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(50) NOT NULL,
    contact_type VARCHAR(10) NOT NULL,
    contact_value VARCHAR(255) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING_OTP',
    continuation_token_hash CHAR(64) NULL UNIQUE,
    otp_verified_at TIMESTAMPTZ NULL,
    expires_at TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '24 hours'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_pending_reg_contact
        UNIQUE (contact_type, contact_value),
    CONSTRAINT chk_pending_reg_name_trimmed_len
        CHECK (name = btrim(name) AND char_length(name) BETWEEN 2 AND 50),
    CONSTRAINT chk_pending_reg_contact_type
        CHECK (contact_type IN ('EMAIL', 'PHONE')),
    CONSTRAINT chk_pending_reg_contact_format
        CHECK (
            (contact_type = 'PHONE' AND contact_value ~ '^\+989[0-9]{9}$') OR
            (contact_type = 'EMAIL' AND contact_value = lower(btrim(contact_value)) AND char_length(contact_value) > 0)
        ),
    CONSTRAINT chk_pending_reg_status
        CHECK (status IN ('PENDING_OTP', 'OTP_VERIFIED')),
    CONSTRAINT chk_pending_reg_verification_consistency
        CHECK (
            (status = 'PENDING_OTP' AND continuation_token_hash IS NULL AND otp_verified_at IS NULL) OR
            (status = 'OTP_VERIFIED' AND continuation_token_hash IS NOT NULL AND otp_verified_at IS NOT NULL)
        ),
    -- Exact fixed 24-hour lifetime (BR-005); never extended
    CONSTRAINT chk_pending_reg_expires
        CHECK (expires_at = created_at + INTERVAL '24 hours')
);

CREATE INDEX idx_pending_registrations_expires_at
    ON pending_registrations (expires_at ASC);

-- ============================================================================
-- 3. contact_change_requests (24-Hour Profile Contact Change Requests)
-- ============================================================================
CREATE TABLE contact_change_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    contact_type VARCHAR(10) NOT NULL,
    new_contact_value VARCHAR(255) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '24 hours'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_contact_change_user_type
        UNIQUE (user_id, contact_type),
    CONSTRAINT chk_contact_change_type
        CHECK (contact_type IN ('EMAIL', 'PHONE')),
    CONSTRAINT chk_contact_change_format
        CHECK (
            (contact_type = 'PHONE' AND new_contact_value ~ '^\+989[0-9]{9}$') OR
            (contact_type = 'EMAIL' AND new_contact_value = lower(btrim(new_contact_value)) AND char_length(new_contact_value) > 0)
        ),
    -- Exact fixed 24-hour lifetime (BR-008); a replacing request resets both columns
    CONSTRAINT chk_contact_change_expires
        CHECK (expires_at = created_at + INTERVAL '24 hours')
);

CREATE INDEX idx_contact_change_requests_expires_at
    ON contact_change_requests (expires_at ASC);

-- ============================================================================
-- 4. user_sessions (Multi-Device Sessions)
-- ============================================================================
CREATE TABLE user_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    user_agent TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    absolute_expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ NULL,

    CONSTRAINT chk_user_sessions_expires
        CHECK (absolute_expires_at > created_at)
);

CREATE INDEX idx_user_sessions_active_user
    ON user_sessions (user_id)
    WHERE revoked_at IS NULL;

-- Batch cleanup of expired sessions (cascades to session_refresh_tokens)
CREATE INDEX idx_user_sessions_absolute_expires_at
    ON user_sessions (absolute_expires_at ASC);

-- ============================================================================
-- 5. session_refresh_tokens (Token Rotation & Reuse Detection)
-- The token row is re-read after locking the parent session. Order: used/revoked
-- -> reuse; unused but expires_at <= NOW() -> 401 without rotation; else rotate.
-- Any token with rotated_at or revoked_at set is a reuse and revokes the whole
-- session immediately (FR-005, UC-004; no grace window). Concurrent refreshes are
-- serialized by user_sessions FOR UPDATE and coordinated client-side (design
-- document section 3.1). Rows are kept until the parent session is deleted
-- (ON DELETE CASCADE).
-- ============================================================================
CREATE TABLE session_refresh_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES user_sessions(session_id) ON DELETE CASCADE,
    token_hash CHAR(64) NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    rotated_at TIMESTAMPTZ NULL,
    revoked_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_refresh_tokens_expires
        CHECK (expires_at > created_at)
);

CREATE UNIQUE INDEX uq_active_refresh_token_per_session
    ON session_refresh_tokens (session_id)
    WHERE rotated_at IS NULL AND revoked_at IS NULL;

CREATE INDEX idx_session_refresh_tokens_session_id
    ON session_refresh_tokens (session_id);

-- ============================================================================
-- 6. notes (Core Notes Entity)
-- sort_order has NO DEFAULT: the Service always assigns it explicitly
-- (MAX(section) + 1000, design document section 4.2).
-- ============================================================================
CREATE TABLE notes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    note_type VARCHAR(16) NOT NULL DEFAULT 'TEXT',
    title VARCHAR(200) NOT NULL DEFAULT '',
    content_html TEXT NULL,
    content_plain_text TEXT NULL,
    color_code VARCHAR(16) NOT NULL DEFAULT 'DEFAULT',
    is_pinned BOOLEAN NOT NULL DEFAULT FALSE,
    status VARCHAR(16) NOT NULL DEFAULT 'ACTIVE',
    previous_status VARCHAR(16) NULL,
    sort_order BIGINT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    trashed_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_notes_type
        CHECK (note_type IN ('TEXT', 'CHECKLIST')),
    CONSTRAINT chk_notes_title_trimmed
        CHECK (title = btrim(title)),
    CONSTRAINT chk_notes_content_pair
        CHECK ((content_html IS NULL) = (content_plain_text IS NULL)),
    CONSTRAINT chk_notes_checklist_no_body
        CHECK (note_type = 'TEXT' OR (content_html IS NULL AND content_plain_text IS NULL)),
    CONSTRAINT chk_notes_plain_text_len
        CHECK (content_plain_text IS NULL OR char_length(content_plain_text) <= 20000),
    CONSTRAINT chk_notes_color_code
        CHECK (color_code IN (
            'DEFAULT', 'CORAL', 'PEACH', 'SAND', 'MINT', 'SAGE',
            'FOG', 'STORM', 'DUSK', 'BLOSSOM', 'CLAY', 'CHALK'
        )),
    CONSTRAINT chk_notes_status
        CHECK (status IN ('ACTIVE', 'ARCHIVED', 'TRASHED')),
    CONSTRAINT chk_notes_previous_status
        CHECK (previous_status IS NULL OR previous_status IN ('ACTIVE', 'ARCHIVED')),
    CONSTRAINT chk_notes_pin_only_when_active
        CHECK (status = 'ACTIVE' OR is_pinned = FALSE),
    CONSTRAINT chk_notes_trash_consistency
        CHECK (
            (status = 'TRASHED' AND trashed_at IS NOT NULL AND previous_status IS NOT NULL) OR
            (status <> 'TRASHED' AND trashed_at IS NULL AND previous_status IS NULL)
        ),
    CONSTRAINT chk_notes_version_positive
        CHECK (version >= 1)
);

-- ACTIVE board (Pinned + Others) with deterministic tie-breaker
CREATE INDEX idx_notes_active_board
    ON notes (user_id, is_pinned DESC, sort_order DESC, created_at DESC, id DESC)
    WHERE status = 'ACTIVE';

-- ARCHIVED view with deterministic tie-breaker
CREATE INDEX idx_notes_archived_board
    ON notes (user_id, sort_order DESC, created_at DESC, id DESC)
    WHERE status = 'ARCHIVED';

-- Search / filter results ordered by updated_at DESC, id DESC (FR-029)
CREATE INDEX idx_notes_user_status_updated
    ON notes (user_id, status, updated_at DESC, id DESC);

-- 7-day trash purge ordered by (trashed_at ASC, id ASC) (FR-032)
CREATE INDEX idx_notes_trashed_at
    ON notes (trashed_at ASC, id ASC)
    WHERE status = 'TRASHED';

CREATE INDEX idx_notes_title_trgm
    ON notes USING GIN (normalize_persian_search(title) gin_trgm_ops);

CREATE INDEX idx_notes_content_plain_trgm
    ON notes USING GIN (normalize_persian_search(content_plain_text) gin_trgm_ops);

-- ============================================================================
-- 7. note_checklist_items (Single-Level Checklist Items)
-- Items may exist only for CHECKLIST notes; enforced in the Service under
-- notes FOR UPDATE (every item write already takes that lock with If-Match).
-- ============================================================================
CREATE TABLE note_checklist_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    note_id UUID NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    text VARCHAR(500) NOT NULL,
    is_checked BOOLEAN NOT NULL DEFAULT FALSE,
    sort_order INTEGER NOT NULL, -- Explicitly assigned in Service (no DEFAULT)
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Deferrable constraint allows atomic batch renumbering during Drag & Drop
    CONSTRAINT uq_checklist_note_sort_order
        UNIQUE (note_id, sort_order) DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT chk_checklist_item_text_trimmed_len
        CHECK (text = btrim(text) AND char_length(text) BETWEEN 1 AND 500),
    CONSTRAINT chk_checklist_item_sort_order
        CHECK (sort_order >= 0)
);

CREATE INDEX idx_note_checklist_items_note_order
    ON note_checklist_items (note_id, is_checked ASC, sort_order ASC);

CREATE INDEX idx_note_checklist_items_text_trgm
    ON note_checklist_items USING GIN (normalize_persian_search(text) gin_trgm_ops);

-- ============================================================================
-- 8. note_images (Note Image Attachments)
-- ============================================================================
CREATE TABLE note_images (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    note_id UUID NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    file_url TEXT NOT NULL UNIQUE, -- Private internal storage key (NOT a public URL)
    mime_type VARCHAR(32) NOT NULL, -- Detected from magic bytes, never from the client header
    file_size_bytes INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_note_images_mime_type
        CHECK (mime_type IN ('image/jpeg', 'image/png', 'image/webp')),
    CONSTRAINT chk_note_images_size
        CHECK (file_size_bytes > 0 AND file_size_bytes <= 5242880)
);

-- Display order (created_at ASC, id ASC) is deterministic, also for copied notes
CREATE INDEX idx_note_images_note_created
    ON note_images (note_id, created_at ASC, id ASC);

-- ============================================================================
-- 9. note_versions (Text & Checklist Version History Snapshots)
-- content_plain_snapshot structure (design document section 2.7):
--   TEXT:      {"text": "<plain text>"}
--   CHECKLIST: {"items": [{"text": "<item>", "is_checked": <bool>}, ...]}  (array order = display order)
-- ============================================================================
CREATE TABLE note_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    note_id UUID NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    note_type_snapshot VARCHAR(16) NOT NULL,
    title_snapshot VARCHAR(200) NOT NULL DEFAULT '',
    content_plain_snapshot JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_note_versions_type
        CHECK (note_type_snapshot IN ('TEXT', 'CHECKLIST')),
    CONSTRAINT chk_note_versions_snapshot_structure
        CHECK (
            jsonb_typeof(content_plain_snapshot) = 'object' AND (
                (
                    note_type_snapshot = 'TEXT' AND
                    content_plain_snapshot ? 'text' AND
                    jsonb_typeof(content_plain_snapshot -> 'text') = 'string' AND
                    (content_plain_snapshot - 'text') = '{}'::jsonb
                ) OR (
                    note_type_snapshot = 'CHECKLIST' AND
                    content_plain_snapshot ? 'items' AND
                    jsonb_typeof(content_plain_snapshot -> 'items') = 'array' AND
                    (content_plain_snapshot - 'items') = '{}'::jsonb
                )
            )
        )
);

CREATE INDEX idx_note_versions_note_created
    ON note_versions (note_id, created_at DESC, id DESC);

-- ============================================================================
-- 10. labels (User Labels)
-- ============================================================================
CREATE TABLE labels (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(50) NOT NULL,
    normalized_name VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_labels_user_normalized
        UNIQUE (user_id, normalized_name),
    CONSTRAINT chk_labels_name_trimmed_len
        CHECK (name = btrim(name) AND char_length(name) BETWEEN 1 AND 50),
    CONSTRAINT chk_labels_normalized_len
        CHECK (char_length(normalized_name) BETWEEN 1 AND 50)
);

-- ============================================================================
-- 11. note_labels (Many-to-Many, composite PK per SRS Section 7)
-- Same-owner rule (note.user_id = label.user_id) is enforced in the Service (NFR-010).
-- ============================================================================
CREATE TABLE note_labels (
    note_id UUID NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    label_id UUID NOT NULL REFERENCES labels(id) ON DELETE CASCADE,

    PRIMARY KEY (note_id, label_id)
);

CREATE INDEX idx_note_labels_label_id
    ON note_labels (label_id, note_id);
