"""LocalDiskStorage: files on the shared /app/storage volume (ADR-005).

api and worker mount the same volume at STORAGE_ROOT; the proxy never sees it
(ADR-003). Writes go to a temporary file in the target folder and are then
renamed into place, so a reader never sees a half-written file. Blocking file
calls run in a worker thread so they do not stall the event loop.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import Path
from typing import BinaryIO

from anyio import to_thread

from app.storage.base import (
    InvalidStorageKeyError,
    StorageKeyNotFoundError,
    validate_key,
)

CHUNK_SIZE = 64 * 1024
# Temporary files start with this prefix; they are never listed as keys.
TEMP_PREFIX = ".tmp-"


class LocalDiskStorage:
    def __init__(self, root: str | os.PathLike[str]) -> None:
        # The root need not exist yet; it is created on the first save.
        self._root = Path(root).resolve()

    def _path(self, key: str) -> Path:
        parts = validate_key(key)
        path = self._root.joinpath(*parts)
        # Defence in depth: a symlink inside the root must not lead outside it.
        resolved = path.resolve()
        if not resolved.is_relative_to(self._root):
            raise InvalidStorageKeyError("storage key leaves the storage root")
        return path

    async def save(self, key: str, data: bytes) -> str:
        path = self._path(key)
        await to_thread.run_sync(_write_atomic, path, data)
        return key

    async def open(self, key: str) -> AsyncIterator[bytes]:
        path = self._path(key)
        try:
            handle = await to_thread.run_sync(path.open, "rb")
        except (FileNotFoundError, IsADirectoryError, NotADirectoryError) as exc:
            raise StorageKeyNotFoundError(key) from exc
        return _stream(handle)

    async def delete(self, key: str) -> None:
        path = self._path(key)
        await to_thread.run_sync(lambda: path.unlink(missing_ok=True))

    async def list_older_than(self, cutoff: datetime) -> list[str]:
        return await to_thread.run_sync(self._list_older_than, cutoff.timestamp())

    def _list_older_than(self, cutoff_ts: float) -> list[str]:
        if not self._root.is_dir():
            return []
        keys: list[str] = []
        for dirpath, _dirnames, filenames in os.walk(self._root):
            for name in filenames:
                if name.startswith(TEMP_PREFIX):
                    continue
                full = Path(dirpath, name)
                try:
                    if full.stat().st_mtime >= cutoff_ts:
                        continue
                except FileNotFoundError:
                    continue  # deleted meanwhile
                key = full.relative_to(self._root).as_posix()
                try:
                    validate_key(key)
                except InvalidStorageKeyError:
                    continue  # not a file this app wrote
                keys.append(key)
        return sorted(keys)


def _write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=TEMP_PREFIX, dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


async def _stream(fh: BinaryIO) -> AsyncIterator[bytes]:
    try:
        while chunk := await to_thread.run_sync(fh.read, CHUNK_SIZE):
            yield chunk
    finally:
        await to_thread.run_sync(fh.close)
