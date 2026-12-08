"""Async database engine (SQLAlchemy 2 + asyncpg)."""

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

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
