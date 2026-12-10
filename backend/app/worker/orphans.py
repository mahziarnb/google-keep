"""sweep_orphan_files (P7-T04, ADR-005).

Removes stored files that no row points to (neither note_images.file_url
nor users.avatar_url) and that were last modified more than 24 hours ago.
Such files are left behind when deleting a file after its row failed
(design document 5.1 and 5.3). The 24-hour margin protects an upload whose
row is not committed yet. Deleting a file is idempotent, so the job is too.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from sqlalchemy import text

from app.db import transaction
from app.storage import StorageService
from app.worker.purge import SessionFactory

if TYPE_CHECKING:
    from app.worker.jobs import JobContext

logger = logging.getLogger("app.worker")

ORPHAN_AGE = timedelta(hours=24)
CHECK_BATCH = 500


async def run_sweep_orphan_files(
    session_factory: SessionFactory, storage: StorageService, now: datetime | None = None
) -> int:
    """Delete unreferenced files older than 24 hours; returns how many were removed."""
    cutoff = (now or datetime.now(UTC)) - ORPHAN_AGE
    keys = await storage.list_older_than(cutoff)
    removed = 0
    for start in range(0, len(keys), CHECK_BATCH):
        chunk = keys[start : start + CHECK_BATCH]
        async with session_factory() as session, transaction(session):
            used = set(
                (
                    await session.execute(
                        text(
                            "SELECT file_url FROM note_images WHERE file_url = ANY(:keys) "
                            "UNION SELECT avatar_url FROM users WHERE avatar_url = ANY(:keys)"
                        ),
                        {"keys": chunk},
                    )
                )
                .scalars()
                .all()
            )
        for key in chunk:
            if key in used:
                continue
            try:
                await storage.delete(key)
            except Exception:
                logger.exception("sweep_orphan_files: could not delete %s", key)
            else:
                removed += 1
    if removed:
        logger.info("sweep_orphan_files: removed %d file(s)", removed)
    return removed


async def sweep_orphan_files(ctx: JobContext) -> None:
    await run_sweep_orphan_files(ctx.session_factory, ctx.storage)
