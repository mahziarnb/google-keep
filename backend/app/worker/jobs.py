"""Job interface and registry (ADR-006).

Each job is an idempotent async function: running it twice, or after a
partial run, must cause no extra effect or damage. Jobs open their own
database connections and work in batches, each batch in its own transaction.
The real jobs (purge_trash, purge_pending_registrations,
purge_contact_change_requests, purge_expired_sessions, sweep_orphan_files)
arrive in later phases; the skeleton registers none.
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


# Run in this order on every round.
JOBS: tuple[Job, ...] = ()
