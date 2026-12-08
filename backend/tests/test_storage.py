"""P1-T08: StorageService and LocalDiskStorage (ADR-005)."""

import os
import re
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.main import create_app
from app.settings import Settings
from app.storage import (
    InvalidStorageKeyError,
    LocalDiskStorage,
    StorageKeyNotFoundError,
    StorageService,
    make_key,
)
from app.storage.local import TEMP_PREFIX

from .helpers import UNREACHABLE_DATABASE_URL

pytestmark = pytest.mark.anyio


async def read_all(storage: StorageService, key: str) -> bytes:
    return b"".join([chunk async for chunk in await storage.open(key)])


@pytest.fixture
def storage(tmp_path: Path) -> LocalDiskStorage:
    return LocalDiskStorage(tmp_path / "storage")


async def test_storage_roundtrip(storage: LocalDiskStorage, tmp_path: Path) -> None:
    key = make_key("notes", "webp")
    data = os.urandom(200_000)  # larger than one read chunk
    returned = await storage.save(key, data)
    assert returned == key
    assert await read_all(storage, key) == data
    assert (tmp_path / "storage" / key).read_bytes() == data


async def test_storage_returns_relative_key_only(storage: LocalDiskStorage) -> None:
    key = make_key("avatars", "png")
    returned = await storage.save(key, b"x")
    assert re.fullmatch(r"avatars/[0-9a-f]{32}\.png", returned)
    assert not os.path.isabs(returned)
    assert "\\" not in returned


def test_storage_make_key() -> None:
    a, b = make_key("notes", "jpg"), make_key("notes", "jpg")
    assert a != b
    assert re.fullmatch(r"notes/[0-9a-f]{32}\.jpg", a)
    with pytest.raises(InvalidStorageKeyError):
        make_key("notes", "svg")
    with pytest.raises(InvalidStorageKeyError):
        make_key("../etc", "png")  # type: ignore[arg-type]


async def test_storage_delete_idempotent(storage: LocalDiskStorage) -> None:
    key = make_key("notes", "png")
    await storage.delete(key)  # never existed
    await storage.save(key, b"data")
    await storage.delete(key)
    await storage.delete(key)  # already gone
    with pytest.raises(StorageKeyNotFoundError):
        await storage.open(key)


async def test_storage_open_missing(storage: LocalDiskStorage) -> None:
    with pytest.raises(StorageKeyNotFoundError):
        await storage.open(make_key("notes", "png"))


@pytest.mark.parametrize(
    "key",
    [
        "",
        "..",
        "../secret",
        "notes/../../secret",
        "notes/./x.png",
        "/etc/passwd",
        "notes//x.png",
        "notes\\..\\x.png",
        "C:/Windows/win.ini",
        "notes/x.png\x00",
        "notes/.hidden",
        "notes/x y.png",
    ],
)
async def test_storage_path_traversal(storage: LocalDiskStorage, key: str) -> None:
    with pytest.raises(InvalidStorageKeyError):
        await storage.save(key, b"x")
    with pytest.raises(InvalidStorageKeyError):
        await storage.open(key)
    with pytest.raises(InvalidStorageKeyError):
        await storage.delete(key)


async def test_storage_symlink_outside_root_rejected(tmp_path: Path) -> None:
    root = tmp_path / "storage"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    try:
        (root / "notes").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("creating symlinks is not allowed here")
    storage = LocalDiskStorage(root)
    with pytest.raises(InvalidStorageKeyError):
        await storage.save(make_key("notes", "png"), b"x")
    assert list(outside.iterdir()) == []


async def test_storage_atomic_write_leaves_no_temp_file(
    storage: LocalDiskStorage, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    key = make_key("notes", "png")
    await storage.save(key, b"old")

    def broken_replace(src: str, dst: str) -> None:
        raise OSError("disk full")

    monkeypatch.setattr("app.storage.local.os.replace", broken_replace)
    with pytest.raises(OSError, match="disk full"):
        await storage.save(key, b"new")
    monkeypatch.undo()

    # The old file is untouched and no temporary file is left behind.
    assert await read_all(storage, key) == b"old"
    folder = tmp_path / "storage" / "notes"
    assert [p.name for p in folder.iterdir()] == [key.split("/")[1]]


async def test_storage_save_replaces_whole_file(storage: LocalDiskStorage) -> None:
    key = make_key("avatars", "jpg")
    await storage.save(key, b"a" * 1000)
    await storage.save(key, b"b")
    assert await read_all(storage, key) == b"b"


async def test_storage_list_older_than(storage: LocalDiskStorage, tmp_path: Path) -> None:
    assert await storage.list_older_than(datetime.now(UTC)) == []  # root missing

    old_note, old_avatar, new_note = (
        make_key("notes", "png"),
        make_key("avatars", "jpg"),
        make_key("notes", "webp"),
    )
    for key in (old_note, old_avatar, new_note):
        await storage.save(key, b"x")
    two_days_ago = time.time() - 2 * 86400
    for key in (old_note, old_avatar):
        os.utime(tmp_path / "storage" / key, (two_days_ago, two_days_ago))
    # A leftover temporary file is never reported as a key.
    temp = tmp_path / "storage" / "notes" / f"{TEMP_PREFIX}abc"
    temp.write_bytes(b"partial")
    os.utime(temp, (two_days_ago, two_days_ago))

    cutoff = datetime.now(UTC) - timedelta(hours=24)
    keys = await storage.list_older_than(cutoff)
    assert keys == sorted([old_note, old_avatar])
    assert all(not os.path.isabs(k) and "\\" not in k for k in keys)


def test_storage_root_from_settings(tmp_path: Path) -> None:
    env = {
        "APP_ENV": "development",
        "DATABASE_URL": UNREACHABLE_DATABASE_URL,
        "APP_ORIGIN": "https://localhost",
    }
    assert Settings.from_env(env).storage_root == "/app/storage"
    settings = Settings.from_env({**env, "STORAGE_ROOT": str(tmp_path)})
    assert settings.storage_root == str(tmp_path)
    app = create_app(settings)
    assert isinstance(app.state.storage, LocalDiskStorage)
