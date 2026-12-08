"""Labels and the note-label link (DDL tables 10 and 11)."""

import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.columns import timestamp_now, uuid_pk


class Label(Base):
    __tablename__ = "labels"
    __table_args__ = (
        UniqueConstraint("user_id", "normalized_name", name="uq_labels_user_normalized"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(50))
    # Normalized for the per-user uniqueness check (BR-021).
    normalized_name: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime] = timestamp_now()
    updated_at: Mapped[datetime] = timestamp_now()


class NoteLabel(Base):
    __tablename__ = "note_labels"
    __table_args__ = (Index("idx_note_labels_label_id", "label_id", "note_id"),)

    # Composite primary key (SRS section 7). Same owner for note and label is
    # checked in the service (NFR-010).
    note_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("notes.id", ondelete="CASCADE"), primary_key=True
    )
    label_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("labels.id", ondelete="CASCADE"), primary_key=True
    )
