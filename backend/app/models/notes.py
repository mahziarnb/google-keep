"""Notes, checklist items, images and version snapshots (DDL tables 6 to 9)."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    literal_column,
)
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.columns import timestamp_now, uuid_pk


def _trgm_index(name: str, column: str) -> Index:
    """GIN pg_trgm index on normalize_persian_search(column) (BR-022)."""
    # The label only names the expression so postgresql_ops can refer to it.
    expression = func.normalize_persian_search(literal_column(column)).label(f"{column}_search")
    return Index(
        name,
        expression,
        postgresql_using="gin",
        postgresql_ops={f"{column}_search": "gin_trgm_ops"},
    )


class Note(Base):
    __tablename__ = "notes"
    __table_args__ = (
        Index(
            "idx_notes_active_board",
            "user_id",
            sql_text("is_pinned DESC"),
            sql_text("sort_order DESC"),
            sql_text("created_at DESC"),
            sql_text("id DESC"),
            postgresql_where=sql_text("status = 'ACTIVE'"),
        ),
        Index(
            "idx_notes_archived_board",
            "user_id",
            sql_text("sort_order DESC"),
            sql_text("created_at DESC"),
            sql_text("id DESC"),
            postgresql_where=sql_text("status = 'ARCHIVED'"),
        ),
        Index(
            "idx_notes_user_status_updated",
            "user_id",
            "status",
            sql_text("updated_at DESC"),
            sql_text("id DESC"),
        ),
        Index(
            "idx_notes_trashed_at",
            "trashed_at",
            "id",
            postgresql_where=sql_text("status = 'TRASHED'"),
        ),
        _trgm_index("idx_notes_title_trgm", "title"),
        _trgm_index("idx_notes_content_plain_trgm", "content_plain_text"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"))
    note_type: Mapped[str] = mapped_column(String(16), server_default=sql_text("'TEXT'"))
    title: Mapped[str] = mapped_column(String(200), server_default=sql_text("''"))
    content_html: Mapped[str | None] = mapped_column(Text)
    content_plain_text: Mapped[str | None] = mapped_column(Text)
    color_code: Mapped[str] = mapped_column(String(16), server_default=sql_text("'DEFAULT'"))
    is_pinned: Mapped[bool] = mapped_column(Boolean, server_default=sql_text("false"))
    status: Mapped[str] = mapped_column(String(16), server_default=sql_text("'ACTIVE'"))
    previous_status: Mapped[str | None] = mapped_column(String(16))
    # No default: the service always sets it (design document 4.2).
    sort_order: Mapped[int] = mapped_column(BigInteger)
    # Optimistic locking counter (FR-017); updated explicitly by the services.
    version: Mapped[int] = mapped_column(Integer, server_default=sql_text("1"))
    trashed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = timestamp_now()
    updated_at: Mapped[datetime] = timestamp_now()


class NoteChecklistItem(Base):
    __tablename__ = "note_checklist_items"
    __table_args__ = (
        # Deferred, so a reorder can renumber all items in one transaction.
        UniqueConstraint(
            "note_id",
            "sort_order",
            name="uq_checklist_note_sort_order",
            deferrable=True,
            initially="DEFERRED",
        ),
        Index("idx_note_checklist_items_note_order", "note_id", "is_checked", "sort_order"),
        _trgm_index("idx_note_checklist_items_text_trgm", "text"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    note_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("notes.id", ondelete="CASCADE"))
    text: Mapped[str] = mapped_column(String(500))
    is_checked: Mapped[bool] = mapped_column(Boolean, server_default=sql_text("false"))
    # No default: the service always sets it.
    sort_order: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = timestamp_now()
    updated_at: Mapped[datetime] = timestamp_now()


class NoteImage(Base):
    __tablename__ = "note_images"
    __table_args__ = (Index("idx_note_images_note_created", "note_id", "created_at", "id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    note_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("notes.id", ondelete="CASCADE"))
    # Private storage key, never a public URL (ADR-005).
    file_url: Mapped[str] = mapped_column(Text, unique=True)
    # Detected from the file's magic bytes, never from the client (design document 4.10).
    mime_type: Mapped[str] = mapped_column(String(32))
    file_size_bytes: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = timestamp_now()


class NoteVersion(Base):
    __tablename__ = "note_versions"
    __table_args__ = (
        Index(
            "idx_note_versions_note_created",
            "note_id",
            sql_text("created_at DESC"),
            sql_text("id DESC"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    note_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("notes.id", ondelete="CASCADE"))
    note_type_snapshot: Mapped[str] = mapped_column(String(16))
    title_snapshot: Mapped[str] = mapped_column(String(200), server_default=sql_text("''"))
    # {"text": ...} or {"items": [...]} (design document 2.7).
    content_plain_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = timestamp_now()
