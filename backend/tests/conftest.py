import os
from collections.abc import AsyncIterator, Callable

import httpx
import pytest
from fastapi import FastAPI


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def test_database_url() -> str:
    # Real PostgreSQL 16.16 only, never SQLite (ADR-010). Shared database
    # fixtures arrive with P1-T06; until then the URL is passed in explicitly.
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("TEST_DATABASE_URL is not set (postgresql+asyncpg://... of a PostgreSQL 16.16)")
    return url


@pytest.fixture
async def client_for() -> AsyncIterator[Callable[[FastAPI], httpx.AsyncClient]]:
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

