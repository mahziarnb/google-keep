"""Worker loop and single-run lock (ADR-006).

Every round starts by taking a session-level `pg_try_advisory_lock` on its
own dedicated connection (not from the pool, not a transaction-level lock).
If another worker holds it, the round is skipped and logged. The lock
connection stays open for the whole round; jobs use their own connections.
The lock is released in `finally` and the connection is closed; if the
process dies, PostgreSQL drops the connection and with it the lock.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Sequence

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

from app.worker.heartbeat import Heartbeat
from app.worker.jobs import Job, JobContext

logger = logging.getLogger("app.worker")

# Fixed key for the worker's advisory lock ("barg" + 1).
WORKER_LOCK_KEY = 0x6261_7267_0000_0001


def make_lock_engine(database_url: str) -> AsyncEngine:
    """Engine without a pool, so closing the connection really ends the
    database session and can never hand a locked connection to someone else."""
    return create_async_engine(database_url, poolclass=NullPool, connect_args={"timeout": 3})


async def run_round(
    lock_engine: AsyncEngine,
    jobs: Sequence[Job],
    ctx: JobContext,
    heartbeat: Heartbeat,
) -> bool:
    """Run every job once under the lock. Returns False if the round was
    skipped because another worker holds the lock."""
    async with lock_engine.connect() as raw_conn:
        conn = await raw_conn.execution_options(isolation_level="AUTOCOMMIT")
        got = await conn.scalar(text("SELECT pg_try_advisory_lock(:key)"), {"key": WORKER_LOCK_KEY})
        if not got:
            logger.info("round skipped: another worker holds the lock")
            return False
        try:
            for job in jobs:
                try:
                    await job.run(ctx)
                except Exception:
                    # One failing job must not stop the others; it is retried
                    # next round and its stale heartbeat shows in the healthcheck.
                    logger.exception("job failed: %s", job.name)
                else:
                    heartbeat.job_succeeded(job.name)
                    logger.info("job done: %s", job.name)
        finally:
            # If this fails, closing the connection below still frees the lock.
            await conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": WORKER_LOCK_KEY})
    return True


async def run_forever(
    lock_engine: AsyncEngine,
    jobs: Sequence[Job],
    ctx: JobContext,
    heartbeat: Heartbeat,
    interval_seconds: float,
    stop: asyncio.Event,
) -> None:
    """Run a round every `interval_seconds` until `stop` is set."""
    while not stop.is_set():
        heartbeat.alive()
        try:
            await run_round(lock_engine, jobs, ctx, heartbeat)
        except Exception:
            # For example the database is unreachable: log and try next round.
            logger.exception("round failed")
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval_seconds)
        except TimeoutError:
            pass
    logger.info("worker stopped")
