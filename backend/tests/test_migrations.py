"""The first migration runs the reference DDL unchanged (P2-T01, ADR-004)."""

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.sqlscript import split_statements
from tests.helpers import BACKEND_DIR, run_alembic

pytestmark = pytest.mark.anyio

DDL_REFERENCE = BACKEND_DIR.parent / "docs" / "noteapp_mvp_postgresql14_ddl.sql"
DDL_IN_MIGRATION = BACKEND_DIR / "alembic" / "versions" / "0001_initial_schema.sql"

APP_TABLES_SQL = text(
    "SELECT count(*) FROM pg_tables WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
)
APP_OBJECTS_SQL = text(
    "SELECT"
    " (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
    "   WHERE n.nspname = 'public' AND c.relname NOT LIKE 'alembic_version%'),"
    " (SELECT count(*) FROM pg_proc WHERE proname = 'normalize_persian_search'),"
    " (SELECT count(*) FROM pg_extension WHERE extname = 'pg_trgm')"
)


async def test_migration_sql_is_the_reference_ddl():
    # Byte-for-byte: the DDL file is never edited (CLAUDE.md), and the
    # migration must not drift from it.
    assert DDL_IN_MIGRATION.read_bytes() == DDL_REFERENCE.read_bytes()


async def test_migration_ddl_statement_count():
    # pg_trgm, the search function, 11 tables and 17 indexes.
    statements = split_statements(DDL_IN_MIGRATION.read_text(encoding="utf-8"))
    kinds = [" ".join(s.split()[:3]) for s in statements]
    assert kinds.count("CREATE EXTENSION IF") == 1
    assert kinds.count("CREATE OR REPLACE") == 1
    assert sum(s.startswith("CREATE TABLE") for s in statements) == 11
    assert sum(s.startswith(("CREATE INDEX", "CREATE UNIQUE INDEX")) for s in statements) == 17
    assert len(statements) == 30


async def test_migration_upgrade_downgrade(migrated_engine: AsyncEngine):
    # Runs inside one transaction that is rolled back, so the shared test
    # database stays at head for the other tests (PostgreSQL DDL is transactional).
    async with migrated_engine.connect() as conn:
        tx = await conn.begin()
        try:
            assert (await conn.execute(APP_TABLES_SQL)).scalar_one() == 11

            await conn.run_sync(run_alembic, "downgrade", "base")
            assert tuple((await conn.execute(APP_OBJECTS_SQL)).one()) == (0, 0, 0)
            version_rows = (
                await conn.execute(text("SELECT count(*) FROM alembic_version"))
            ).scalar_one()
            assert version_rows == 0

            await conn.run_sync(run_alembic, "upgrade", "head")
            assert (await conn.execute(APP_TABLES_SQL)).scalar_one() == 11
            version = (await conn.execute(text("SELECT version_num FROM alembic_version"))).one()
            assert version == ("0001",)
        finally:
            await tx.rollback()


async def test_migration_runs_as_app_role_without_superuser(migrated_engine: AsyncEngine):
    # The migrate service uses the app role (ADR-004): it owns the schema
    # objects, and pg_trgm is a trusted extension it may create.
    async with migrated_engine.connect() as conn:
        owners = (
            await conn.execute(
                text(
                    "SELECT DISTINCT tableowner = current_user FROM pg_tables "
                    "WHERE schemaname = 'public'"
                )
            )
        ).scalars()
        assert list(owners) == [True]
