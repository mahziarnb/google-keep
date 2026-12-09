"""Make a copy of a note (P6-T07: FR-020, BR-015).

* The copy is a new note: new id, ACTIVE, not pinned, new created_at and
  updated_at, version 1, on top of Others (FR-020; design document 4.2),
  even when the original is pinned or archived.
* It takes the title, body and formatting, the checklist with its ticks
  and order, the colour, the labels, and an independent copy of every
  image file: each copy has its own storage key, so deleting one never
  touches the other (FR-020; design document 2.1, file_url UNIQUE).
* The original's version history is not copied (BR-015), and the original
  itself does not change: no version, updated_at or snapshot (design
  document 4.3).
* A trashed original is read-only: 409 NOTE_IS_TRASHED (FR-020
  precondition). Another user's note is 404 (NFR-010).
* Order of writing (design document 4.7): the image files are copied
  first, then one transaction under the board mutex inserts everything;
  if the transaction fails the copied files are deleted again.
"""

import logging
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.domain.notes import ItemIn, has_valid_content, note_empty
from app.images.avatar import EXTENSION
from app.models import Note, NoteChecklistItem, NoteImage, NoteLabel
from app.services.board import lock_board, top_of_section
from app.services.notes import NoteView, _items_by_note, note_not_found, note_view
from app.storage.base import StorageService, make_key

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _CopiedFile:
    source_image_id: uuid.UUID
    key: str


async def _source_images(
    session: AsyncSession, user_id: uuid.UUID, note_id: uuid.UUID
) -> list[tuple[uuid.UUID, str, str]]:
    """(image id, key, mime type) of the user's note, or 404 / 409 for the note."""
    async with transaction(session):
        status = await session.scalar(
            select(Note.status).where(Note.id == note_id, Note.user_id == user_id)
        )
        if status is None:
            raise note_not_found()
        if status == "TRASHED":
            raise AppError(409, "NOTE_IS_TRASHED")
        rows = await session.execute(
            select(NoteImage.id, NoteImage.file_url, NoteImage.mime_type)
            .where(NoteImage.note_id == note_id)
            .order_by(NoteImage.created_at, NoteImage.id)
        )
        return [(r.id, r.file_url, r.mime_type) for r in rows]


async def _copy_file(storage: StorageService, key: str, mime_type: str) -> str:
    stream = await storage.open(key)
    data = b"".join([chunk async for chunk in stream])
    new_key = make_key("notes", EXTENSION[mime_type])  # type: ignore[index]
    await storage.save(new_key, data)
    return new_key


async def _delete_quietly(storage: StorageService, keys: list[str]) -> None:
    for key in keys:
        try:
            await storage.delete(key)
        except Exception:
            logger.exception("could not delete stored file %s", key)


async def copy_note(
    session: AsyncSession, storage: StorageService, user_id: uuid.UUID, note_id: uuid.UUID
) -> NoteView:
    copied: list[_CopiedFile] = []
    try:
        for image_id, key, mime_type in await _source_images(session, user_id, note_id):
            copied.append(_CopiedFile(image_id, await _copy_file(storage, key, mime_type)))
        view, unused = await _insert_copy(session, user_id, note_id, copied)
    except BaseException:
        await _delete_quietly(storage, [c.key for c in copied])
        raise
    # Files of images removed from the original while they were copied.
    await _delete_quietly(storage, unused)
    return view


async def _insert_copy(
    session: AsyncSession, user_id: uuid.UUID, note_id: uuid.UUID, copied: list[_CopiedFile]
) -> tuple[NoteView, list[str]]:
    """Insert the copy; also return the copied keys it did not use."""
    async with transaction(session):
        await lock_board(session, user_id)
        source = (
            await session.execute(
                select(Note)
                .where(Note.id == note_id, Note.user_id == user_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        ).scalar_one_or_none()
        if source is None:
            raise note_not_found()
        if source.status == "TRASHED":
            raise AppError(409, "NOTE_IS_TRASHED")
        items = (await _items_by_note(session, [source.id])).get(source.id, [])
        # Images as they are now, under the lock: one removed after its file
        # was copied is left out, one added since is not in this copy.
        images = {
            r.id: r
            for r in (
                await session.execute(select(NoteImage).where(NoteImage.note_id == source.id))
            ).scalars()
        }
        kept = [c for c in copied if c.source_image_id in images]
        if not has_valid_content(
            source.title,
            source.content_plain_text,
            [ItemIn(i.text, i.is_checked) for i in items],
            len(kept),
        ):
            raise note_empty()
        copy = Note(
            user_id=user_id,
            note_type=source.note_type,
            title=source.title,
            content_html=source.content_html,
            content_plain_text=source.content_plain_text,
            color_code=source.color_code,
            sort_order=await top_of_section(session, user_id, "OTHERS"),
        )
        session.add(copy)
        await session.flush()
        session.add_all(
            NoteChecklistItem(
                note_id=copy.id, text=i.text, is_checked=i.is_checked, sort_order=i.sort_order
            )
            for i in items
        )
        session.add_all(
            NoteImage(
                note_id=copy.id,
                file_url=c.key,
                mime_type=images[c.source_image_id].mime_type,
                file_size_bytes=images[c.source_image_id].file_size_bytes,
                # Keeps the display order (created_at, id; design document 4.7).
                created_at=images[c.source_image_id].created_at,
            )
            for c in kept
        )
        label_ids = await session.scalars(
            select(NoteLabel.label_id).where(NoteLabel.note_id == source.id)
        )
        session.add_all(NoteLabel(note_id=copy.id, label_id=label_id) for label_id in label_ids)
        await session.flush()
        await session.refresh(copy)
        unused = [c.key for c in copied if c.source_image_id not in images]
        return await note_view(session, copy), unused
