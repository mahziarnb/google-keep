"""The test infrastructure itself (P1-T06, ADR-010)."""

import pytest
from fastapi import Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session

pytestmark = pytest.mark.anyio


async def test_smoke_db_connection(db_session):
    version = (await db_session.execute(text("SHOW server_version"))).scalar_one()
    assert version.startswith("16.16"), version
    # pg_trgm ships with the image and must be installable (ADR-004).
    available = (
        await db_session.execute(
            text("SELECT count(*) FROM pg_available_extensions WHERE name = 'pg_trgm'")
        )
    ).scalar_one()
    assert available == 1


@pytest.mark.parametrize("run", [1, 2])
async def test_db_is_clean_for_each_test(db_session, run):
    # Runs twice; the second run would fail if the first one's table survived.
    exists = (
        await db_session.execute(text("SELECT to_regclass('isolation_probe') IS NOT NULL"))
    ).scalar_one()
    assert exists is False
    await db_session.execute(text("CREATE TABLE isolation_probe (id int)"))
    await db_session.execute(text("INSERT INTO isolation_probe VALUES (1)"))
    await db_session.commit()  # only releases a savepoint; still rolled back


async def test_api_client_shares_the_test_session(api_app, api_client, db_session):
    # A request handled by the app sees what the test wrote in db_session,
    # because both use the same rolled-back transaction.
    @api_app.get("/api/_test/probe")
    async def probe(session: AsyncSession = Depends(get_session)) -> dict:
        return {"v": (await session.execute(text("SELECT v FROM probe"))).scalar_one()}

    await db_session.execute(text("CREATE TABLE probe (v int)"))
    await db_session.execute(text("INSERT INTO probe VALUES (7)"))
    response = await api_client.get("/api/_test/probe")
    assert response.status_code == 200
    assert response.json() == {"v": 7}
