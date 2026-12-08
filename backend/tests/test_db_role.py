"""The app's database role has no superuser rights (ADR-004).

Run against the Compose database with the application role, e.g.
TEST_DATABASE_URL=postgresql+asyncpg://noteapp:<APP_DB_PASSWORD>@127.0.0.1:<DB_HOST_PORT>/noteapp
"""

import pytest
from sqlalchemy import text

from app.db import make_engine

pytestmark = pytest.mark.anyio


async def test_db_role_not_superuser(test_database_url):
    engine = make_engine(test_database_url)
    try:
        async with engine.connect() as conn:
            row = (
                await conn.execute(
                    text(
                        "SELECT rolsuper, rolcreaterole, rolcreatedb, rolbypassrls "
                        "FROM pg_roles WHERE rolname = current_user"
                    )
                )
            ).one()
    finally:
        await engine.dispose()
    assert tuple(row) == (False, False, False, False)
