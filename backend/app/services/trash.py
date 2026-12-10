"""Trash: move, restore, permanent delete and empty (P7-T03).

FR-031, BR-013, BR-023, BR-024, BR-025, UC-006, NFR-010; SRS 4.6; design
document 4.1, 4.2, 4.3 and 5.3.

* Move to trash and restore take the board mutex, then the note row
  (design document 4.1). Both check If-Match, add one to the version, leave
  updated_at alone and never snapshot (SRS 4.6).
* Move to trash keeps the status in previous_status, unpins the note and
  sets trashed_at (BR-024, BR-025). Its content, colour and labels stay.
* Restore puts the note back in previous_status (ACTIVE when missing),
  unpinned, on top of that section, and clears previous_status and
  trashed_at. Restore is allowed only within 7 days (168 hours) of
  trashed_at: later it is 410 NOTE_EXPIRED, because the purge job may
  already be deleting the note's files (design document 5.2).
* Permanent delete and empty trash are "row first, then files" (design
  document 5.3): the rows are deleted and committed, then the image files
  are removed; a file that cannot be removed is logged and left behind.
  Neither needs If-Match (SRS 4.6: no version). A note outside the trash
  cannot be deleted: 409 NOTE_NOT_TRASHED.
"""

import logging
import uuid
from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.models import Note, NoteImage
from app.services.board import Section, lock_board, top_of_section
from app.services.notes import (
    NoteView,
    _bump,
    _lock_note,
    note_view,
    note_views,
    version_conflict,
)
from app.storage.base import StorageService

logger = logging.getLogger(__name__)

RESTORE_WINDOW = timedelta(hours=168)


def note_not_trashed() -> AppError:
    return AppError(409, "NOTE_NOT_TRASHED")


async def move_to_trash(
    session: AsyncSession, user_id: uuid.UUID, note_id: uuid.UUID, expected_version: int
) -> NoteView:
    """FR-031 step 1. A note already in the trash is answered unchanged."""
    async with transaction(session):
        await lock_board(session, user_id)
        note = await _lock_note(session, user_id, note_id)
        if note.version != expected_version:
            raise version_conflict(note.version)
        if note.status == "TRASHED":
            return await note_view(session, note)
        updated = await _bump(
            session,
            note,
            expected_version,
            {
                "status": "TRASHED",
                "previous_status": note.status,
                "is_pinned": False,
                "trashed_at": func.now(),
            },
            touch_updated_at=False,
        )
        return await note_view(session, updated)


async def restore(
    session: AsyncSession, user_id: uuid.UUID, note_id: uuid.UUID, expected_version: int
) -> NoteView:
    """FR-031 step 2, BR-025. A note outside the trash is answered unchanged."""
    async with transaction(session):
        await lock_board(session, user_id)
        note = await _lock_note(session, user_id, note_id)
        if note.version != expected_version:
            raise version_conflict(note.version)
        if note.status != "TRASHED":
            return await note_view(session, note)
        expired = await session.scalar(
            select(Note.trashed_at <= func.now() - RESTORE_WINDOW).where(Note.id == note.id)
        )
        if expired:
            raise AppError(410, "NOTE_EXPIRED")
        status = note.previous_status if note.previous_status == "ARCHIVED" else "ACTIVE"
        section: Section = "ARCHIVED" if status == "ARCHIVED" else "OTHERS"
        updated = await _bump(
            session,
            note,
            expected_version,
            {
                "status": status,
                "previous_status": None,
                "is_pinned": False,
                "trashed_at": None,
                "sort_order": await top_of_section(session, user_id, section),
            },
            touch_updated_at=False,
        )
        return await note_view(session, updated)


async def list_trash(session: AsyncSession, user_id: uuid.UUID) -> list[NoteView]:
    """The trash, latest trashed first (trashed_at, then id, descending). No paging."""
    async with transaction(session):
        notes = (
            (
                await session.execute(
                    select(Note)
                    .where(Note.user_id == user_id, Note.status == "TRASHED")
                    .order_by(Note.trashed_at.desc(), Note.id.desc())
                    .execution_options(populate_existing=True)
                )
            )
            .scalars()
            .all()
        )
        return await note_views(session, list(notes))


async def _delete_rows(
    session: AsyncSession, user_id: uuid.UUID, note_ids: list[uuid.UUID]
) -> list[str]:
    """Delete the given notes and return their image keys (rows already locked)."""
    if not note_ids:
        return []
    keys = list(
        (await session.execute(select(NoteImage.file_url).where(NoteImage.note_id.in_(note_ids))))
        .scalars()
        .all()
    )
    # Cascades to items, images, versions and label links (DDL).
    await session.execute(delete(Note).where(Note.id.in_(note_ids), Note.user_id == user_id))
    return keys


async def _remove_files(storage: StorageService, keys: list[str]) -> None:
    for key in keys:
        try:
            await storage.delete(key)
        except Exception:
            logger.exception("could not delete stored file %s", key)


async def delete_forever(
    session: AsyncSession, storage: StorageService, user_id: uuid.UUID, note_id: uuid.UUID
) -> None:
    """FR-031 step 3 for one note: row first, then files (design document 5.3)."""
    async with transaction(session):
        note = await _lock_note(session, user_id, note_id)
        if note.status != "TRASHED":
            raise note_not_trashed()
        keys = await _delete_rows(session, user_id, [note.id])
    await _remove_files(storage, keys)


async def empty_trash(session: AsyncSession, storage: StorageService, user_id: uuid.UUID) -> int:
    """FR-031 step 3 for the whole trash. Returns how many notes were deleted.

    The trashed notes are locked in id order (design document 5.3), so a
    restore running at the same time either finishes first (and its note is
    no longer in the trash) or waits and then finds the note gone (404).
    """
    async with transaction(session):
        ids = list(
            (
                await session.execute(
                    select(Note.id)
                    .where(Note.user_id == user_id, Note.status == "TRASHED")
                    .order_by(Note.id.asc())
                    .with_for_update()
                )
            )
            .scalars()
            .all()
        )
        keys = await _delete_rows(session, user_id, ids)
    await _remove_files(storage, keys)
    return len(ids)
