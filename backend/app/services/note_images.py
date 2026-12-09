"""Note images (P6-T03: FR-025, BR-018, BR-011, BR-013, NFR-005, NFR-010; ADR-003, ADR-005).

* Every file passes the checks of design document 4.10 first (size, magic
  bytes, Pillow header); notes accept JPEG, PNG and WebP. Images are stored
  as uploaded (EXIF is removed only for profile pictures, NFR-005).
* Order of writing (design document 4.7): the file first, then the database
  transaction; if the transaction fails the file is deleted again at once.
* Adding to an existing note takes notes FOR UPDATE with If-Match, then
  checks BR-018: at most 5 images and 20 MB in total per note. Adding or
  removing an image adds 1 to the version and touches updated_at, without a
  snapshot (SRS 4.6). A trashed note is read-only (FR-031).
* Removing (design document 5.1): the row goes first and is committed, then
  the file is deleted, best effort. Removing the last image of an image-only
  note does not trash it; leaving the editor does (design document 4.5).
* Files are served only through the API, to the note's owner (ADR-003,
  NFR-010): another user's note or image is 404, like a missing one.
"""

import asyncio
import logging
import uuid
from collections.abc import AsyncIterator

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.images.avatar import EXTENSION
from app.images.validation import ImageType, check_image
from app.models import Note, NoteImage
from app.services.notes import (
    NoteView,
    StoredImage,
    _bump,
    _check_writable,
    _lock_note,
    create_note,
    note_not_found,
    note_view,
)
from app.storage.base import StorageKeyNotFoundError, StorageService, make_key

logger = logging.getLogger(__name__)

NOTE_IMAGE_TYPES: frozenset[ImageType] = frozenset({"image/jpeg", "image/png", "image/webp"})
MAX_IMAGES = 5  # BR-018
MAX_TOTAL_BYTES = 20 * 1024 * 1024  # BR-018


def image_not_found() -> AppError:
    return AppError(404, "IMAGE_NOT_FOUND")


async def _delete_quietly(storage: StorageService, key: str) -> None:
    try:
        await storage.delete(key)
    except Exception:
        logger.exception("could not delete stored file %s", key)


async def _store(storage: StorageService, data: bytes) -> StoredImage:
    """Check the upload (design document 4.10) and write it under a new key."""
    checked = await asyncio.to_thread(check_image, data, NOTE_IMAGE_TYPES)
    key = make_key("notes", EXTENSION[checked.mime_type])
    await storage.save(key, data)
    return StoredImage(key, checked.mime_type, len(data))


async def create_note_with_image(
    session: AsyncSession,
    storage: StorageService,
    user_id: uuid.UUID,
    *,
    title: str,
    content_html: str | None,
    data: bytes,
) -> NoteView:
    """The first image on a note that is not saved yet: one transaction (design document 4.7)."""
    stored = await _store(storage, data)
    try:
        return await create_note(
            session,
            user_id,
            note_type="TEXT",
            title=title,
            content_html=content_html,
            items=[],
            image=stored,
        )
    except BaseException:
        await _delete_quietly(storage, stored.key)
        raise


async def add_image(
    session: AsyncSession,
    storage: StorageService,
    user_id: uuid.UUID,
    note_id: uuid.UUID,
    expected_version: int,
    data: bytes,
) -> NoteView:
    stored = await _store(storage, data)
    try:
        async with transaction(session):
            note = await _lock_note(session, user_id, note_id)
            _check_writable(note, expected_version)
            count, total = (
                await session.execute(
                    select(func.count(), func.coalesce(func.sum(NoteImage.file_size_bytes), 0))
                    .select_from(NoteImage)
                    .where(NoteImage.note_id == note.id)
                )
            ).one()
            if count >= MAX_IMAGES:
                raise AppError(422, "TOO_MANY_IMAGES", {"max": MAX_IMAGES})
            if total + stored.size_bytes > MAX_TOTAL_BYTES:
                raise AppError(422, "IMAGES_TOTAL_TOO_LARGE", {"max_bytes": MAX_TOTAL_BYTES})
            session.add(
                NoteImage(
                    note_id=note.id,
                    file_url=stored.key,
                    mime_type=stored.mime_type,
                    file_size_bytes=stored.size_bytes,
                )
            )
            await session.flush()
            updated = await _bump(session, note, expected_version, {}, touch_updated_at=True)
            return await note_view(session, updated)
    except BaseException:
        await _delete_quietly(storage, stored.key)
        raise


async def remove_image(
    session: AsyncSession,
    storage: StorageService,
    user_id: uuid.UUID,
    note_id: uuid.UUID,
    image_id: uuid.UUID,
    expected_version: int,
) -> NoteView:
    async with transaction(session):
        note = await _lock_note(session, user_id, note_id)
        _check_writable(note, expected_version)
        key = await session.scalar(
            delete(NoteImage)
            .where(NoteImage.id == image_id, NoteImage.note_id == note.id)
            .returning(NoteImage.file_url)
        )
        if key is None:
            raise image_not_found()
        updated = await _bump(session, note, expected_version, {}, touch_updated_at=True)
        view = await note_view(session, updated)
    await _delete_quietly(storage, key)
    return view


async def open_image(
    session: AsyncSession,
    storage: StorageService,
    user_id: uuid.UUID,
    note_id: uuid.UUID,
    image_id: uuid.UUID,
) -> tuple[AsyncIterator[bytes], str]:
    """One image of the user's own note, in any status: (byte stream, media type)."""
    async with transaction(session):
        owned = await session.scalar(
            select(Note.id).where(Note.id == note_id, Note.user_id == user_id)
        )
        if owned is None:
            raise note_not_found()
        row = (
            await session.execute(
                select(NoteImage.file_url, NoteImage.mime_type).where(
                    NoteImage.id == image_id, NoteImage.note_id == note_id
                )
            )
        ).one_or_none()
    if row is None:
        raise image_not_found()
    try:
        stream = await storage.open(row.file_url)
    except StorageKeyNotFoundError as exc:
        raise image_not_found() from exc
    return stream, row.mime_type
