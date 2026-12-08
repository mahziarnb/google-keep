"""Shared test fixtures (P1-T06, ADR-010).

Tests run only on a real PostgreSQL 16.16 given by TEST_DATABASE_URL, never on
SQLite. The easiest way is `scripts/check` from the repository root, which
starts a throwaway database for the run.

Clean database per test: `db_session` opens a connection, starts a transaction
and rolls it back after the test, so nothing a test writes (rows or even
tables) is visible to the next test. Before the first such test, the
database is migrated to the latest Alembic revision (P2-T01), so every test
sees the full schema. `api_client` routes the app's
`get_session` dependency to that same session. Tests that need real commits
from several connections (concurrency tests, later phases) must clean up
after themselves explicitly.
"""

import os
from collections.abc import AsyncIterator, Callable
from urllib.parse import urlsplit

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.db import get_session, make_engine
from app.main import create_app
from tests.helpers import make_settings, run_alembic


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="session")
def test_database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail(
            "TEST_DATABASE_URL is not set. Run scripts/check from the repository root, "
            "or point it at a throwaway PostgreSQL 16.16 database whose name ends in _test."
        )
    parts = urlsplit(url)
    if not parts.scheme.startswith("postgresql"):
        pytest.fail("TEST_DATABASE_URL must be PostgreSQL (never SQLite, ADR-010)")
    # Guard against running tests on real data, e.g. the Development database.
    if not parts.path.rstrip("/").endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must name a database ending in _test")
    return url


@pytest.fixture(scope="session")
async def test_engine(test_database_url: str) -> AsyncIterator[AsyncEngine]:
    engine = make_engine(test_database_url)
    yield engine
    await engine.dispose()


@pytest.fixture(scope="session")
async def migrated_engine(test_engine: AsyncEngine) -> AsyncEngine:
    """The test engine, with the database at `alembic upgrade head` (committed)."""
    async with test_engine.begin() as conn:
        await conn.run_sync(run_alembic, "upgrade", "head")
    return test_engine


@pytest.fixture
async def db_session(migrated_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """A session inside a transaction that is always rolled back."""
    async with migrated_engine.connect() as conn:
        outer = await conn.begin()
        # Code under test may call commit(); with "create_savepoint" that only
        # releases a savepoint, and the outer transaction still rolls back.
        session = AsyncSession(
            bind=conn,
            join_transaction_mode="create_savepoint",
            # Same as the app's session factory (app/db.py).
            expire_on_commit=False,
        )
        try:
            yield session
        finally:
            await session.close()
            await outer.rollback()


@pytest.fixture
async def api_app(db_session: AsyncSession, test_database_url: str) -> AsyncIterator[FastAPI]:
    """The app, with its `get_session` dependency bound to `db_session`."""
    app = create_app(make_settings(database_url=test_database_url))

    async def _session_override() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = _session_override
    yield app
    await app.state.engine.dispose()


@pytest.fixture
async def api_client(api_app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=api_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
async def client_for() -> AsyncIterator[Callable[[FastAPI], httpx.AsyncClient]]:
    """Clients for apps a test builds itself (e.g. with special settings)."""
    apps: list[FastAPI] = []
    clients: list[httpx.AsyncClient] = []

    def _make(app: FastAPI) -> httpx.AsyncClient:
        apps.append(app)
        client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
        clients.append(client)
        return client

    yield _make
    for client in clients:
        await client.aclose()
    for app in apps:
        await app.state.engine.dispose()
