"""Schema after the migrations matches the design document (P2-T02).

Automates items 1 and 2 of the checklist in section 6 of the design document:
11 tables, the 35 named CHECK constraints (section 2.9), the GIN pg_trgm
indexes, the partial indexes and the DEFERRABLE INITIALLY DEFERRED unique
constraint; then the trim, content-pair and sort_order rules on real inserts.
"""

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.anyio

TABLES = {
    "users",
    "pending_registrations",
    "contact_change_requests",
    "user_sessions",
    "session_refresh_tokens",
    "notes",
    "note_checklist_items",
    "note_images",
    "note_versions",
    "labels",
    "note_labels",
}

# Design document section 2.9, table by table.
CHECK_CONSTRAINTS = {
    "users": {
        "chk_users_name_trimmed_len",
        "chk_users_email_normalized",
        "chk_users_phone_e164_iran",
        "chk_users_at_least_one_contact",
        "chk_users_status",
    },
    "pending_registrations": {
        "chk_pending_reg_name_trimmed_len",
        "chk_pending_reg_contact_type",
        "chk_pending_reg_contact_format",
        "chk_pending_reg_status",
        "chk_pending_reg_verification_consistency",
        "chk_pending_reg_expires",
    },
    "contact_change_requests": {
        "chk_contact_change_type",
        "chk_contact_change_format",
        "chk_contact_change_expires",
    },
    "user_sessions": {"chk_user_sessions_expires"},
    "session_refresh_tokens": {"chk_refresh_tokens_expires"},
    "notes": {
        "chk_notes_type",
        "chk_notes_title_trimmed",
        "chk_notes_content_pair",
        "chk_notes_checklist_no_body",
        "chk_notes_plain_text_len",
        "chk_notes_color_code",
        "chk_notes_status",
        "chk_notes_previous_status",
        "chk_notes_pin_only_when_active",
        "chk_notes_trash_consistency",
        "chk_notes_version_positive",
    },
    "note_checklist_items": {
        "chk_checklist_item_text_trimmed_len",
        "chk_checklist_item_sort_order",
    },
    "note_images": {"chk_note_images_mime_type", "chk_note_images_size"},
    "note_versions": {"chk_note_versions_type", "chk_note_versions_snapshot_structure"},
    "labels": {"chk_labels_name_trimmed_len", "chk_labels_normalized_len"},
}

GIN_TRGM_INDEXES = {
    "idx_notes_title_trgm": ("notes", "title"),
    "idx_notes_content_plain_trgm": ("notes", "content_plain_text"),
    "idx_note_checklist_items_text_trgm": ("note_checklist_items", "text"),
}

PARTIAL_INDEXES = {
    "idx_user_sessions_active_user": "(revoked_at IS NULL)",
    "uq_active_refresh_token_per_session": "((rotated_at IS NULL) AND (revoked_at IS NULL))",
    "idx_notes_active_board": "((status)::text = 'ACTIVE'::text)",
    "idx_notes_archived_board": "((status)::text = 'ARCHIVED'::text)",
    "idx_notes_trashed_at": "((status)::text = 'TRASHED'::text)",
}

NAMED_UNIQUE_CONSTRAINTS = {
    "uq_pending_reg_contact",
    "uq_contact_change_user_type",
    "uq_checklist_note_sort_order",
    "uq_labels_user_normalized",
}


async def _rows(session: AsyncSession, sql: str) -> list[tuple]:
    return [tuple(r) for r in (await session.execute(text(sql))).all()]


async def test_schema_tables(db_session):
    rows = await _rows(
        db_session,
        "SELECT tablename FROM pg_tables WHERE schemaname = 'public' "
        "AND tablename <> 'alembic_version'",
    )
    assert {r[0] for r in rows} == TABLES


async def test_schema_check_constraints_35(db_session):
    rows = await _rows(
        db_session,
        "SELECT cl.relname, co.conname FROM pg_constraint co "
        "JOIN pg_class cl ON cl.oid = co.conrelid "
        "JOIN pg_namespace n ON n.oid = cl.relnamespace "
        "WHERE co.contype = 'c' AND n.nspname = 'public'",
    )
    assert len(rows) == 35
    found: dict[str, set[str]] = {}
    for table, name in rows:
        found.setdefault(table, set()).add(name)
    assert found == CHECK_CONSTRAINTS
    assert sum(len(names) for names in CHECK_CONSTRAINTS.values()) == 35


async def test_schema_indexes(db_session):
    indexes = {
        name: (table, definition)
        for name, table, definition in await _rows(
            db_session,
            "SELECT indexname, tablename, indexdef FROM pg_indexes WHERE schemaname = 'public'",
        )
    }

    # GIN pg_trgm on the normalized search text (BR-022).
    for name, (table, column) in GIN_TRGM_INDEXES.items():
        index_table, definition = indexes[name]
        assert index_table == table
        assert "USING gin" in definition
        # PostgreSQL shows VARCHAR columns with a ::text cast in the definition.
        assert any(
            f"normalize_persian_search({expr}) gin_trgm_ops" in definition
            for expr in (column, f"({column})::text")
        ), definition
    gin_count = sum("gin_trgm_ops" in d for _, d in indexes.values())
    assert gin_count == len(GIN_TRGM_INDEXES)

    # Partial indexes and their conditions.
    partial = {name: d.split(" WHERE ", 1)[1] for name, (_, d) in indexes.items() if " WHERE " in d}
    assert partial == PARTIAL_INDEXES
    assert indexes["uq_active_refresh_token_per_session"][1].startswith("CREATE UNIQUE INDEX")

    # search function is IMMUTABLE, so it can be used in the indexes above.
    volatility = await _rows(
        db_session,
        "SELECT provolatile::text FROM pg_proc WHERE proname = 'normalize_persian_search'",
    )
    assert volatility == [("i",)]


async def test_schema_unique_and_deferrable_constraints(db_session):
    rows = await _rows(
        db_session,
        "SELECT co.conname, co.condeferrable, co.condeferred FROM pg_constraint co "
        "JOIN pg_namespace n ON n.oid = co.connamespace "
        "WHERE co.contype = 'u' AND n.nspname = 'public' AND co.conname LIKE 'uq\\_%'",
    )
    assert {r[0] for r in rows} == NAMED_UNIQUE_CONSTRAINTS
    deferred = {name for name, deferrable, initially in rows if deferrable and initially}
    assert deferred == {"uq_checklist_note_sort_order"}
    # No other constraint in the schema is deferrable.
    others = await _rows(
        db_session,
        "SELECT count(*) FROM pg_constraint co JOIN pg_namespace n ON n.oid = co.connamespace "
        "WHERE n.nspname = 'public' AND co.condeferrable "
        "AND co.conname <> 'uq_checklist_note_sort_order'",
    )
    assert others == [(0,)]


# --- Checklist item 2: rules enforced by the database on real inserts ---


async def _expect_violation(session: AsyncSession, sql: str, params: dict, constraint: str):
    """Run sql in a savepoint and check it fails on the named constraint."""
    savepoint = await session.begin_nested()
    with pytest.raises((IntegrityError, DBAPIError)) as excinfo:
        await session.execute(text(sql), params)
    await savepoint.rollback()
    assert constraint in str(excinfo.value.orig)


async def _insert_user(session: AsyncSession) -> uuid.UUID:
    user_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO users (id, name, email, password_hash) "
            "VALUES (:id, 'کاربر نمونه', :email, 'x')"
        ),
        {"id": user_id, "email": f"{user_id.hex}@example.com"},
    )
    return user_id


async def _insert_note(session: AsyncSession, user_id: uuid.UUID, note_type: str) -> uuid.UUID:
    note_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO notes (id, user_id, note_type, sort_order) "
            "VALUES (:id, :user_id, :note_type, 1000)"
        ),
        {"id": note_id, "user_id": user_id, "note_type": note_type},
    )
    return note_id


# btrim() removes spaces only (the DDL's rule); other whitespace is the
# service's job (design document 2.2).
@pytest.mark.parametrize("name", [" علی", "علی ", "  علی  "])
async def test_check_trim_rules(db_session, name):
    # name, title and checklist text with leading or trailing spaces are rejected.
    await _expect_violation(
        db_session,
        "INSERT INTO users (name, email, password_hash) VALUES (:name, 'a@example.com', 'x')",
        {"name": name},
        "chk_users_name_trimmed_len",
    )
    user_id = await _insert_user(db_session)
    await _expect_violation(
        db_session,
        "INSERT INTO notes (user_id, title, sort_order) VALUES (:user_id, :title, 1000)",
        {"user_id": user_id, "title": name},
        "chk_notes_title_trimmed",
    )
    note_id = await _insert_note(db_session, user_id, "CHECKLIST")
    await _expect_violation(
        db_session,
        "INSERT INTO note_checklist_items (note_id, text, sort_order) VALUES (:note_id, :text, 0)",
        {"note_id": note_id, "text": name},
        "chk_checklist_item_text_trimmed_len",
    )
    await _expect_violation(
        db_session,
        "INSERT INTO labels (user_id, name, normalized_name) VALUES (:user_id, :name, 'x')",
        {"user_id": user_id, "name": name},
        "chk_labels_name_trimmed_len",
    )


async def test_check_trim_rules_accept_trimmed_values(db_session):
    user_id = await _insert_user(db_session)
    await db_session.execute(
        text("INSERT INTO notes (user_id, title, sort_order) VALUES (:u, 'عنوان', 1000)"),
        {"u": user_id},
    )
    note_id = await _insert_note(db_session, user_id, "CHECKLIST")
    await db_session.execute(
        text("INSERT INTO note_checklist_items (note_id, text, sort_order) VALUES (:n, 'خرید', 0)"),
        {"n": note_id},
    )


async def test_check_content_html_requires_plain_text(db_session):
    user_id = await _insert_user(db_session)
    await _expect_violation(
        db_session,
        "INSERT INTO notes (user_id, content_html, sort_order) VALUES (:u, '<p>x</p>', 1000)",
        {"u": user_id},
        "chk_notes_content_pair",
    )


async def test_note_insert_requires_sort_order(db_session):
    # sort_order has no DEFAULT; the service always sets it (design document 4.2).
    user_id = await _insert_user(db_session)
    await _expect_violation(
        db_session,
        "INSERT INTO notes (user_id) VALUES (:u)",
        {"u": user_id},
        "sort_order",
    )


async def test_checklist_sort_order_unique_is_checked_at_commit(db_session):
    # DEFERRABLE INITIALLY DEFERRED: a duplicate is allowed mid-transaction
    # (renumbering during drag and drop) and rejected only when it commits.
    user_id = await _insert_user(db_session)
    note_id = await _insert_note(db_session, user_id, "CHECKLIST")
    savepoint = await db_session.begin_nested()
    for item in ("اول", "دوم"):
        await db_session.execute(
            text("INSERT INTO note_checklist_items (note_id, text, sort_order) VALUES (:n, :t, 0)"),
            {"n": note_id, "t": item},
        )
    with pytest.raises((IntegrityError, DBAPIError)) as excinfo:
        await db_session.execute(text("SET CONSTRAINTS uq_checklist_note_sort_order IMMEDIATE"))
    await savepoint.rollback()
    assert "uq_checklist_note_sort_order" in str(excinfo.value.orig)
