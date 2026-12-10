"""Job interface and registry (ADR-006).

Each job is an idempotent async function: running it twice, or after a
partial run, must cause no extra effect or damage. Jobs open their own
database connections and work in batches, each batch in its own transaction.
The jobs (P7-T04) live in app.worker.purge and app.worker.orphans.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.settings import Settings
from app.storage import StorageService


@dataclass(frozen=True)
class JobContext:
    settings: Settings
    engine: AsyncEngine
    session_factory: async_sessionmaker[AsyncSession]
    storage: StorageService


@dataclass(frozen=True)
class Job:
    name: str
    run: Callable[[JobContext], Awaitable[None]]


# Imported here, after JobContext, because the job modules refer to it.
from app.worker.orphans import sweep_orphan_files  # noqa: E402
from app.worker.purge import (  # noqa: E402
    purge_contact_change_requests,
    purge_expired_sessions,
    purge_pending_registrations,
    purge_trash,
)

# Run in this order on every round. The trash goes before the orphan sweep,
# so files of purged notes are deleted directly rather than left to the sweep.
JOBS: tuple[Job, ...] = (
    Job("purge_trash", purge_trash),
    Job("purge_pending_registrations", purge_pending_registrations),
    Job("purge_contact_change_requests", purge_contact_change_requests),
    Job("purge_expired_sessions", purge_expired_sessions),
    Job("sweep_orphan_files", sweep_orphan_files),
)
