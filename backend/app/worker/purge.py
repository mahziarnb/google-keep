"""Database purge jobs (P7-T04: FR-032, FR-033, BR-005, BR-025; ADR-005, ADR-006).

Every job works in small batches, each batch in its own transaction, and is
idempotent: running it twice, or after a run that stopped half-way, deletes
nothing extra and breaks nothing.

* purge_trash (FR-032, design document 5.2): notes in the trash for more
  than 168 hours, 20 at a time, locked with FOR UPDATE SKIP LOCKED.
  "Files first, then rows": a note whose files could not all be removed
  keeps its rows (note_images included), so the next round can try again.
  A restore of such a note is already refused (410 NOTE_EXPIRED, P7-T03).
* purge_pending_registrations, purge_contact_change_requests and
  purge_expired_sessions (FR-033, design document 5.4): rows past their
  expiry, 500 at a time. Expiry is also checked on every request (ADR-006),
  so these jobs only keep the tables small; they have no security role.
"""

from __future__ import annotations

import logging
import uuid
from contextlib import AbstractAsyncContextManager
from typing import TYPE_CHECKING, Protocol

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import transaction
from app.storage import StorageService

if TYPE_CHECKING:
    from app.worker.jobs import JobContext

logger = logging.getLogger("app.worker")

TRASH_BATCH = 20
EXPIRED_BATCH = 500
TRASH_RETENTION = "168 hours"


class SessionFactory(Protocol):
    def __call__(self) -> AbstractAsyncContextManager[AsyncSession]: ...


# --- FR-032: trash older than 7 days ------------------------------------------------


async def purge_trash_batch(
    session: AsyncSession, storage: StorageService, skip: set[uuid.UUID]
) -> tuple[int, set[uuid.UUID]]:
    """One batch of design document 5.2, inside the caller's transaction.

    Returns (notes selected, ids whose files could not be removed). Notes in
    `skip` failed earlier in this round and are not tried again until the
    next round.
    """
    await session.execute(text("SET LOCAL lock_timeout = '5s'"))
    rows = await session.execute(
        text(
            "SELECT id FROM notes "
            "WHERE status = 'TRASHED' "
            f"AND trashed_at < now() - INTERVAL '{TRASH_RETENTION}' "
            "AND NOT (id = ANY(:skip)) "
            "ORDER BY trashed_at ASC, id ASC "
            "LIMIT :limit "
            "FOR UPDATE SKIP LOCKED"
        ),
        {"skip": list(skip), "limit": TRASH_BATCH},
    )
    ids = [row[0] for row in rows]
    if not ids:
        return 0, set()
    images = await session.execute(
        text("SELECT note_id, file_url FROM note_images WHERE note_id = ANY(:ids)"),
        {"ids": ids},
    )
    keys_by_note: dict[uuid.UUID, list[str]] = {}
    for note_id, key in images:
        keys_by_note.setdefault(note_id, []).append(key)
    failed: set[uuid.UUID] = set()
    for note_id in ids:
        for key in keys_by_note.get(note_id, []):
            try:
                await storage.delete(key)
            except Exception:
                logger.exception("purge_trash: could not delete %s; note %s kept", key, note_id)
                failed.add(note_id)
                break
    ok = [note_id for note_id in ids if note_id not in failed]
    if ok:
        # Cascades to items, images, versions and label links (DDL).
        await session.execute(text("DELETE FROM notes WHERE id = ANY(:ids)"), {"ids": ok})
    return len(ids), failed


async def purge_trash(ctx: JobContext) -> None:
    await run_purge_trash(ctx.session_factory, ctx.storage)


async def run_purge_trash(session_factory: SessionFactory, storage: StorageService) -> None:
    failed: set[uuid.UUID] = set()
    while True:
        async with session_factory() as session, transaction(session):
            selected, failed_now = await purge_trash_batch(session, storage, failed)
        failed |= failed_now
        if selected < TRASH_BATCH:
            break
    if failed:
        logger.warning("purge_trash: %d note(s) kept for the next round", len(failed))


# --- FR-033: expired temporary rows -------------------------------------------------

_EXPIRED_SQL = {
    "pending_registrations": (
        "WITH expired AS ("
        " SELECT id FROM pending_registrations WHERE expires_at <= now()"
        " ORDER BY expires_at ASC LIMIT :limit FOR UPDATE SKIP LOCKED)"
        " DELETE FROM pending_registrations USING expired"
        " WHERE pending_registrations.id = expired.id"
    ),
    "contact_change_requests": (
        "WITH expired AS ("
        " SELECT id FROM contact_change_requests WHERE expires_at <= now()"
        " ORDER BY expires_at ASC LIMIT :limit FOR UPDATE SKIP LOCKED)"
        " DELETE FROM contact_change_requests USING expired"
        " WHERE contact_change_requests.id = expired.id"
    ),
    # Cascades to session_refresh_tokens.
    "user_sessions": (
        "WITH expired AS ("
        " SELECT session_id FROM user_sessions WHERE absolute_expires_at <= now()"
        " ORDER BY absolute_expires_at ASC LIMIT :limit FOR UPDATE SKIP LOCKED)"
        " DELETE FROM user_sessions USING expired"
        " WHERE user_sessions.session_id = expired.session_id"
    ),
}


async def purge_expired_batch(session: AsyncSession, table: str) -> int:
    """One batch of design document 5.4 for `table`; returns rows deleted."""
    result = await session.execute(text(_EXPIRED_SQL[table]), {"limit": EXPIRED_BATCH})
    return int(getattr(result, "rowcount", 0) or 0)


async def run_purge_expired(session_factory: SessionFactory, table: str) -> int:
    total = 0
    while True:
        async with session_factory() as session, transaction(session):
            deleted = await purge_expired_batch(session, table)
        total += deleted
        if deleted < EXPIRED_BATCH:
            return total


async def purge_pending_registrations(ctx: JobContext) -> None:
    await run_purge_expired(ctx.session_factory, "pending_registrations")


async def purge_contact_change_requests(ctx: JobContext) -> None:
    await run_purge_expired(ctx.session_factory, "contact_change_requests")


async def purge_expired_sessions(ctx: JobContext) -> None:
    await run_purge_expired(ctx.session_factory, "user_sessions")
