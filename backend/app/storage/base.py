"""StorageService interface and storage keys (ADR-005, design document 2.1).

The database stores only relative storage keys such as
`notes/<uuid>.webp` or `avatars/<uuid>.png`, never absolute paths or public
URLs. Keys are built here from a fixed kind and a random UUID, so no user
input ever reaches a file path. Every implementation must reject a key that
could leave the storage root.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Literal, Protocol

from fastapi import Request

KeyKind = Literal["notes", "avatars"]
KEY_KINDS: tuple[KeyKind, ...] = ("notes", "avatars")
EXTENSIONS = ("jpg", "png", "webp")

# Only plain path segments of safe characters, joined by "/".
_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class StorageError(Exception):
    """Base class for storage errors."""


class InvalidStorageKeyError(StorageError, ValueError):
    """The key is not a safe relative key inside the storage root."""


class StorageKeyNotFoundError(StorageError, FileNotFoundError):
    """No file is stored under this key."""


def make_key(kind: KeyKind, extension: str) -> str:
    """A new unguessable relative key, e.g. "notes/3f2c...e1.webp"."""
    if kind not in KEY_KINDS:
        raise InvalidStorageKeyError(f"unknown key kind {kind!r}")
    if extension not in EXTENSIONS:
        raise InvalidStorageKeyError(f"unsupported extension {extension!r}")
    return f"{kind}/{uuid.uuid4().hex}.{extension}"


def validate_key(key: str) -> tuple[str, ...]:
    """Split a relative key into its segments, or raise InvalidStorageKeyError.

    Rejects empty keys, absolute paths, backslashes, drive letters, ".", ".."
    and any segment with characters outside [A-Za-z0-9._-].
    """
    if not isinstance(key, str) or not key or len(key) > 255:
        raise InvalidStorageKeyError("storage key must be a non-empty string")
    if key.startswith("/") or "\\" in key or ":" in key or "\x00" in key:
        raise InvalidStorageKeyError("storage key must be relative")
    parts = tuple(key.split("/"))
    for part in parts:
        if part in ("", ".", "..") or not _SEGMENT_RE.match(part):
            raise InvalidStorageKeyError("storage key has an invalid segment")
    return parts


class StorageService(Protocol):
    """Where user files live. The only MVP implementation is LocalDiskStorage."""

    async def save(self, key: str, data: bytes) -> str:
        """Store data under key (replacing nothing half-written); return the key."""
        ...

    async def open(self, key: str) -> AsyncIterator[bytes]:
        """Stream the file's bytes. Raises StorageKeyNotFoundError if missing."""
        ...

    async def delete(self, key: str) -> None:
        """Delete the file. A missing file counts as success (idempotent)."""
        ...

    async def list_older_than(self, cutoff: datetime) -> list[str]:
        """Relative keys of stored files last modified before cutoff."""
        ...


def get_storage(request: Request) -> StorageService:
    storage: StorageService = request.app.state.storage
    return storage
