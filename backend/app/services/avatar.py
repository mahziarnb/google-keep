"""Profile picture storage (P4-T04: FR-014, BR-010, NFR-010, ADR-003, ADR-005).

* users.avatar_url holds a relative storage key such as "avatars/<uuid>.png",
  never a path or a public URL (ADR-005). Clients get the picture only from
  GET /api/profile/avatar, which serves the signed-in user's own file, so
  there is no id another user could try (NFR-010).
* Replacing (design document 4.8): the new file is written first, then
  users.avatar_url changes in a transaction; only after COMMIT is the old
  file deleted. If the transaction fails, the new file is removed at once.
  File deletes are best effort and idempotent (design document 5.1); a file
  left behind is cleaned up by the worker's orphan job.
"""

import asyncio
import hashlib
import logging
import uuid
from collections.abc import AsyncIterator

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.images.avatar import process_avatar
from app.models import User
from app.storage.base import StorageKeyNotFoundError, StorageService, make_key

logger = logging.getLogger(__name__)

MEDIA_TYPES = {"jpg": "image/jpeg", "png": "image/png"}


def avatar_version(key: str | None) -> str | None:
    """A short tag that changes with every new picture, for cache busting."""
    return hashlib.sha256(key.encode()).hexdigest()[:12] if key else None


async def _delete_quietly(storage: StorageService, key: str) -> None:
    try:
        await storage.delete(key)
    except Exception:
        logger.exception("could not delete stored file %s", key)


async def _swap_key(session: AsyncSession, user_id: uuid.UUID, new_key: str | None) -> str | None:
    """Set users.avatar_url; return the previous key."""
    async with transaction(session):
        # Only avatar_url changes: FOR NO KEY UPDATE (design document 4.1).
        old_key = await session.scalar(
            select(User.avatar_url)
            .where(User.id == user_id, User.status == "ACTIVE")
            .with_for_update(key_share=True)
        )
        await session.execute(
            update(User).where(User.id == user_id).values(avatar_url=new_key, updated_at=func.now())
        )
    return old_key


async def upload_avatar(
    session: AsyncSession, storage: StorageService, user_id: uuid.UUID, data: bytes
) -> str:
    """Check, clean and store a new picture; returns its storage key."""
    # Decoding and resizing is CPU work: keep it off the event loop.
    avatar = await asyncio.to_thread(process_avatar, data)
    key = make_key("avatars", avatar.extension)
    await storage.save(key, avatar.data)
    try:
        old_key = await _swap_key(session, user_id, key)
    except BaseException:
        await _delete_quietly(storage, key)
        raise
    if old_key and old_key != key:
        await _delete_quietly(storage, old_key)
    return key


async def remove_avatar(session: AsyncSession, storage: StorageService, user_id: uuid.UUID) -> None:
    """FR-014 step 4. Removing when there is no picture is not an error."""
    old_key = await _swap_key(session, user_id, None)
    if old_key:
        await _delete_quietly(storage, old_key)


async def open_avatar(
    session: AsyncSession, storage: StorageService, user_id: uuid.UUID
) -> tuple[AsyncIterator[bytes], str]:
    """The signed-in user's own picture: (byte stream, media type)."""
    async with transaction(session):
        key = await session.scalar(select(User.avatar_url).where(User.id == user_id))
    if not key:
        raise AppError(404, "AVATAR_NOT_FOUND")
    media_type = MEDIA_TYPES.get(key.rsplit(".", 1)[-1])
    if media_type is None:
        raise AppError(404, "AVATAR_NOT_FOUND")
    try:
        stream = await storage.open(key)
    except StorageKeyNotFoundError as exc:
        raise AppError(404, "AVATAR_NOT_FOUND") from exc
    return stream, media_type
