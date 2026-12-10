"""Worker jobs (P7-T04): FR-032, FR-033, BR-005, BR-025, ADR-005, ADR-006.

Design document 5.2 to 5.4. Jobs run on the test transaction (db_session), so
now() is fixed for the whole test; ages are set relative to it.
"""

import os
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.storage import LocalDiskStorage
from app.worker import purge
from app.worker.orphans import run_sweep_orphan_files
from app.worker.purge import (
    TRASH_BATCH,
    run_purge_expired,
    run_purge_trash,
)
from tests.test_auth_login import _insert_user

pytestmark = pytest.mark.anyio


def _factory(db_session: AsyncSession):  # noqa: ANN202
    """A session factory that hands out the test session without closing it."""

    @asynccontextmanager
    async def make() -> AsyncIterator[AsyncSession]:
        yield db_session

    return make


class FlakyStorage(LocalDiskStorage):
    """Fails to delete the keys in `broken`, like a full or read-only disk."""

    def __init__(self, root: Path, broken: set[str]) -> None:
        super().__init__(root)
        self.broken = broken

    async def delete(self, key: str) -> None:
        if key in self.broken:
            raise OSError("disk says no")
        await super().delete(key)


async def _user(db_session: AsyncSession, phone: str = "+989120000001") -> uuid.UUID:
    user_id: uuid.UUID = await _insert_user(db_session, phone=phone)
    return user_id


async def _note(
    db_session: AsyncSession, user_id: uuid.UUID, *, trashed_hours_ago: float | None
) -> uuid.UUID:
    if trashed_hours_ago is None:
        status = "status = 'ACTIVE'"
    else:
        status = (
            "status = 'TRASHED', previous_status = 'ACTIVE', "
            f"trashed_at = now() - make_interval(secs => {trashed_hours_ago * 3600})"
        )
    note_id = (
        await db_session.execute(
            text(
                "INSERT INTO notes (user_id, title, sort_order) VALUES (:u, 'n', 1000) RETURNING id"
            ),
            {"u": user_id},
        )
    ).scalar_one()
    await db_session.execute(text(f"UPDATE notes SET {status} WHERE id = :id"), {"id": note_id})
    return uuid.UUID(str(note_id))


async def _image(db_session: AsyncSession, storage: LocalDiskStorage, note_id: uuid.UUID) -> str:
    key = f"notes/{uuid.uuid4().hex}.png"
    await storage.save(key, b"png")
    await db_session.execute(
        text(
            "INSERT INTO note_images (note_id, file_url, mime_type, file_size_bytes) "
            "VALUES (:n, :k, 'image/png', 3)"
        ),
        {"n": note_id, "k": key},
    )
    return key


async def _count(db_session: AsyncSession, sql: str, **params: object) -> int:
    value: int = (await db_session.execute(text(sql), params)).scalar_one()
    return value


# --- FR-032: purge_trash -----------------------------------------------------------------------


async def test_fr032_purge_trash_after_168_hours(db_session, tmp_path):
    storage = LocalDiskStorage(tmp_path)
    user = await _user(db_session)
    old = await _note(db_session, user, trashed_hours_ago=168.1)
    young = await _note(db_session, user, trashed_hours_ago=167.9)
    active = await _note(db_session, user, trashed_hours_ago=None)
    old_key = await _image(db_session, storage, old)
    young_key = await _image(db_session, storage, young)
    await db_session.execute(
        text(
            "INSERT INTO note_versions (note_id, title_snapshot, note_type_snapshot, "
            "content_plain_snapshot) VALUES (:n, 'n', 'TEXT', '{\"text\": \"\"}')"
        ),
        {"n": old},
    )
    await run_purge_trash(_factory(db_session), storage)
    ids = {
        row[0]
        for row in await db_session.execute(
            text("SELECT id FROM notes WHERE user_id = :u"), {"u": user}
        )
    }
    assert ids == {young, active}
    assert not (tmp_path / old_key).exists()
    assert (tmp_path / young_key).exists()
    for table in ("note_images", "note_versions"):
        assert (
            await _count(db_session, f"SELECT count(*) FROM {table} WHERE note_id = :n", n=old) == 0
        )


async def test_fr032_file_delete_failure_keeps_the_row_for_next_round(db_session, tmp_path):
    good_root = LocalDiskStorage(tmp_path)
    user = await _user(db_session)
    stuck = await _note(db_session, user, trashed_hours_ago=200)
    fine = await _note(db_session, user, trashed_hours_ago=200)
    stuck_key = await _image(db_session, good_root, stuck)
    await _image(db_session, good_root, fine)
    flaky = FlakyStorage(tmp_path, broken={stuck_key})
    await run_purge_trash(_factory(db_session), flaky)
    left = await _count(db_session, "SELECT count(*) FROM notes WHERE id = :n", n=stuck)
    assert left == 1
    assert (
        await _count(db_session, "SELECT count(*) FROM note_images WHERE note_id = :n", n=stuck)
        == 1
    )
    assert await _count(db_session, "SELECT count(*) FROM notes WHERE id = :n", n=fine) == 0
    # The disk recovers: the next round finishes the job.
    flaky.broken.clear()
    await run_purge_trash(_factory(db_session), flaky)
    assert await _count(db_session, "SELECT count(*) FROM notes WHERE id = :n", n=stuck) == 0
    assert not (tmp_path / stuck_key).exists()


async def test_fr032_purge_trash_works_in_batches(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(purge, "TRASH_BATCH", 2)
    user = await _user(db_session)
    for _ in range(5):
        await _note(db_session, user, trashed_hours_ago=300)
    await run_purge_trash(_factory(db_session), LocalDiskStorage(tmp_path))
    assert await _count(db_session, "SELECT count(*) FROM notes WHERE user_id = :u", u=user) == 0
    assert TRASH_BATCH == 20  # design document 5.2


async def test_fr032_missing_file_counts_as_deleted(db_session, tmp_path):
    storage = LocalDiskStorage(tmp_path)
    user = await _user(db_session)
    note = await _note(db_session, user, trashed_hours_ago=170)
    key = await _image(db_session, storage, note)
    (tmp_path / key).unlink()
    await run_purge_trash(_factory(db_session), storage)
    assert await _count(db_session, "SELECT count(*) FROM notes WHERE id = :n", n=note) == 0


# --- FR-033 / BR-005: expired temporary rows ---------------------------------------------------


async def test_fr033_purge_pending_registrations(db_session):
    for phone, hours in (("+989120000011", 25), ("+989120000012", 23)):
        await db_session.execute(
            text(
                "INSERT INTO pending_registrations (name, contact_type, contact_value, "
                "created_at, expires_at) VALUES ('سارا', 'PHONE', :p, "
                "now() - make_interval(hours => :h), "
                "now() - make_interval(hours => :h) + INTERVAL '24 hours')"
            ),
            {"p": phone, "h": hours},
        )
    deleted = await run_purge_expired(_factory(db_session), "pending_registrations")
    assert deleted == 1
    left = (
        (await db_session.execute(text("SELECT contact_value FROM pending_registrations")))
        .scalars()
        .all()
    )
    assert left == ["+989120000012"]


async def test_fr033_purge_contact_change_requests(db_session):
    user = await _user(db_session)
    other = await _user(db_session, "+989120000002")
    for owner, hours in ((user, 30), (other, 1)):
        await db_session.execute(
            text(
                "INSERT INTO contact_change_requests (user_id, contact_type, new_contact_value, "
                "created_at, expires_at) VALUES (:u, 'EMAIL', 'a@example.com', "
                "now() - make_interval(hours => :h), "
                "now() - make_interval(hours => :h) + INTERVAL '24 hours')"
            ),
            {"u": owner, "h": hours},
        )
    deleted = await run_purge_expired(_factory(db_session), "contact_change_requests")
    assert deleted == 1
    left = (
        (await db_session.execute(text("SELECT user_id FROM contact_change_requests")))
        .scalars()
        .all()
    )
    assert left == [other]


async def test_fr033_purge_expired_sessions_with_their_tokens(db_session):
    user = await _user(db_session)
    sessions = {}
    for name, days in (("expired", -1), ("live", 5)):
        session_id = (
            await db_session.execute(
                text(
                    "INSERT INTO user_sessions (user_id, created_at, absolute_expires_at) "
                    "VALUES (:u, now() - INTERVAL '30 days', now() + make_interval(days => :d)) "
                    "RETURNING session_id"
                ),
                {"u": user, "d": days},
            )
        ).scalar_one()
        await db_session.execute(
            text(
                "INSERT INTO session_refresh_tokens "
                "(session_id, token_hash, created_at, expires_at) "
                "VALUES (:s, :h, now() - INTERVAL '1 day', now() + INTERVAL '1 day')"
            ),
            {"s": session_id, "h": uuid.uuid4().hex * 2},
        )
        sessions[name] = session_id
    deleted = await run_purge_expired(_factory(db_session), "user_sessions")
    assert deleted == 1
    left = (await db_session.execute(text("SELECT session_id FROM user_sessions"))).scalars().all()
    assert left == [sessions["live"]]
    tokens = await _count(
        db_session,
        "SELECT count(*) FROM session_refresh_tokens WHERE session_id = :s",
        s=sessions["expired"],
    )
    assert tokens == 0


async def test_fr033_purge_expired_works_in_batches(db_session, monkeypatch):
    monkeypatch.setattr(purge, "EXPIRED_BATCH", 2)
    user = await _user(db_session)
    for _ in range(5):
        await db_session.execute(
            text(
                "INSERT INTO user_sessions (user_id, created_at, absolute_expires_at) "
                "VALUES (:u, now() - INTERVAL '30 days', now() - INTERVAL '1 day')"
            ),
            {"u": user},
        )
    assert await run_purge_expired(_factory(db_session), "user_sessions") == 5


# --- ADR-005: orphan files ---------------------------------------------------------------------


def _age_file(path: Path, hours: float) -> None:
    stamp = time.time() - hours * 3600
    os.utime(path, (stamp, stamp))


async def test_orphan_sweep_removes_only_old_unreferenced_files(db_session, tmp_path):
    storage = LocalDiskStorage(tmp_path)
    user = await _user(db_session)
    note = await _note(db_session, user, trashed_hours_ago=None)
    used_image = await _image(db_session, storage, note)
    avatar = f"avatars/{uuid.uuid4().hex}.png"
    await storage.save(avatar, b"png")
    await db_session.execute(
        text("UPDATE users SET avatar_url = :k WHERE id = :u"), {"k": avatar, "u": user}
    )
    old_orphan = f"notes/{uuid.uuid4().hex}.png"
    young_orphan = f"notes/{uuid.uuid4().hex}.png"
    for key in (old_orphan, young_orphan):
        await storage.save(key, b"png")
    for key in (used_image, avatar, old_orphan):
        _age_file(tmp_path / key, 25)
    _age_file(tmp_path / young_orphan, 23)
    removed = await run_sweep_orphan_files(_factory(db_session), storage)
    assert removed == 1
    assert not (tmp_path / old_orphan).exists()
    for key in (used_image, avatar, young_orphan):
        assert (tmp_path / key).exists(), key


async def test_orphan_sweep_under_24_hours_is_kept(db_session, tmp_path):
    storage = LocalDiskStorage(tmp_path)
    key = f"avatars/{uuid.uuid4().hex}.png"
    await storage.save(key, b"png")
    _age_file(tmp_path / key, 23.9)
    assert await run_sweep_orphan_files(_factory(db_session), storage) == 0
    # A day later the same file is old enough.
    later = datetime.now(UTC) + timedelta(hours=1)
    assert await run_sweep_orphan_files(_factory(db_session), storage, now=later) == 1


# --- ADR-006: idempotency ----------------------------------------------------------------------


async def test_jobs_idempotent(db_session, tmp_path):
    storage = LocalDiskStorage(tmp_path)
    user = await _user(db_session)
    keep = await _note(db_session, user, trashed_hours_ago=1)
    gone = await _note(db_session, user, trashed_hours_ago=200)
    await _image(db_session, storage, gone)
    orphan = f"notes/{uuid.uuid4().hex}.png"
    await storage.save(orphan, b"png")
    _age_file(tmp_path / orphan, 48)
    factory = _factory(db_session)
    for _ in range(2):
        await run_purge_trash(factory, storage)
        for table in ("pending_registrations", "contact_change_requests", "user_sessions"):
            await run_purge_expired(factory, table)
        await run_sweep_orphan_files(factory, storage)
    ids = (
        (await db_session.execute(text("SELECT id FROM notes WHERE user_id = :u"), {"u": user}))
        .scalars()
        .all()
    )
    assert ids == [keep]
    assert not (tmp_path / orphan).exists()
    assert await _count(db_session, "SELECT count(*) FROM users WHERE id = :u", u=user) == 1
