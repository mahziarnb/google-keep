"""Async database engine and per-request session (SQLAlchemy 2 + asyncpg)."""

from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager

from fastapi import Request
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# Seconds asyncpg waits for a connection before giving up, so /api/health
# answers quickly when the database is down.
CONNECT_TIMEOUT_SECONDS = 3


def make_engine(database_url: str) -> AsyncEngine:
    # Creating the engine does not connect; the first query does.
    return create_async_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={"timeout": CONNECT_TIMEOUT_SECONDS},
    )


def make_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    # expire_on_commit=False: objects stay readable after commit, which is
    # what async code needs (no implicit lazy reload).
    return async_sessionmaker(engine, expire_on_commit=False)


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: one session per request, always closed afterwards.

    The session does not commit by itself; each service decides where its
    transaction starts and ends (e.g. `async with session.begin(): ...`).
    """
    async with request.app.state.session_factory() as session:
        yield session


def transaction(session: AsyncSession) -> AbstractAsyncContextManager[object]:
    """One unit of work: commit on success, roll back on any exception.

    A new transaction normally; a savepoint when the session is already inside
    one (for example in tests, which wrap everything in a rolled-back
    transaction).
    """
    if session.in_transaction():
        return session.begin_nested()
    return session.begin()
