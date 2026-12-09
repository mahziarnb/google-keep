"""Labels on notes and the label view (P6-T06: FR-028, BR-021, BR-023).

* Linking and unlinking are independent of the note's text: a "#name" in
  the body never creates or removes a link (BR-021, FR-028). The editor's
  # suggestions pick from GET /api/labels or create with POST /api/labels,
  then link here.
* A link change moves notes.updated_at but neither checks nor raises the
  version, so it never answers 409 VERSION_CONFLICT; no snapshot
  (SRS 4.6, design document 4.3). Linking a label that is already linked,
  or unlinking one that is not, changes nothing.
* A trashed note is read-only: 409 NOTE_IS_TRASHED (design document 4.3).
* The note and the label must both belong to the user, else 404
  NOTE_NOT_FOUND or LABEL_NOT_FOUND (NFR-010, design document 2.1).
* The label view lists the label's ACTIVE and ARCHIVED notes, never the
  trash (FR-028 step 3).
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.models import Label, Note, NoteLabel
from app.services.labels import label_not_found
from app.services.notes import NoteView, _lock_note, note_view, note_views


@dataclass(frozen=True)
class LabelNotes:
    pinned: list[NoteView]
    others: list[NoteView]
    archived: list[NoteView]


async def _check_label(session: AsyncSession, user_id: uuid.UUID, label_id: uuid.UUID) -> None:
    found = (
        await session.execute(
            select(Label.id).where(Label.id == label_id, Label.user_id == user_id)
        )
    ).first()
    if found is None:
        raise label_not_found()


async def set_label(
    session: AsyncSession,
    user_id: uuid.UUID,
    note_id: uuid.UUID,
    label_id: uuid.UUID,
    *,
    linked: bool,
) -> NoteView:
    """Link (linked=True) or unlink a label; updated_at moves only on a change."""
    async with transaction(session):
        note = await _lock_note(session, user_id, note_id)
        await _check_label(session, user_id, label_id)
        if note.status == "TRASHED":
            raise AppError(409, "NOTE_IS_TRASHED")
        if linked:
            result = await session.execute(
                insert(NoteLabel)
                .values(note_id=note.id, label_id=label_id)
                .on_conflict_do_nothing()
                .returning(NoteLabel.note_id)
            )
        else:
            result = await session.execute(
                delete(NoteLabel)
                .where(NoteLabel.note_id == note.id, NoteLabel.label_id == label_id)
                .returning(NoteLabel.note_id)
            )
        if result.first() is not None:
            note = (
                await session.execute(
                    update(Note)
                    .where(Note.id == note.id)
                    .values(updated_at=func.now())
                    .returning(Note)
                    .execution_options(populate_existing=True, synchronize_session=False)
                )
            ).scalar_one()
        return await note_view(session, note)


async def list_label_notes(
    session: AsyncSession, user_id: uuid.UUID, label_id: uuid.UUID
) -> LabelNotes:
    """FR-028 step 3: the label's active notes in board order, then archived ones.

    Orders follow design document 4.2: Pinned and Others like the board,
    archived by (sort_order, created_at, id) descending.
    """
    async with transaction(session):
        await _check_label(session, user_id, label_id)
        linked = select(NoteLabel.note_id).where(NoteLabel.label_id == label_id)
        notes = list(
            (
                await session.execute(
                    select(Note)
                    .where(
                        Note.user_id == user_id,
                        Note.status.in_(("ACTIVE", "ARCHIVED")),
                        Note.id.in_(linked),
                    )
                    .order_by(
                        (Note.status == "ACTIVE").desc(),
                        Note.is_pinned.desc(),
                        Note.sort_order.desc(),
                        Note.created_at.desc(),
                        Note.id.desc(),
                    )
                    .execution_options(populate_existing=True)
                )
            )
            .scalars()
            .all()
        )
        views = await note_views(session, notes)
    return LabelNotes(
        pinned=[v for v in views if v.status == "ACTIVE" and v.is_pinned],
        others=[v for v in views if v.status == "ACTIVE" and not v.is_pinned],
        archived=[v for v in views if v.status == "ARCHIVED"],
    )
