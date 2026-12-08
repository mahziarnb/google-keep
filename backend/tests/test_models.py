"""The ORM models match the migrated schema (P2-T03, ADR-004)."""

import warnings

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncEngine

from app.models import Base

pytestmark = pytest.mark.anyio


def _diff(connection: Connection) -> list[object]:
    context = MigrationContext.configure(connection, opts={"compare_type": True})
    with warnings.catch_warnings():
        # Alembic cannot reflect expression indexes (the three GIN pg_trgm
        # indexes) and says so with a warning; tests/test_schema.py checks those.
        warnings.filterwarnings("ignore", message=".*expression-based index.*")
        warnings.filterwarnings("ignore", message=".*functional index.*")
        return list(compare_metadata(context, Base.metadata))


async def test_models_match_schema(migrated_engine: AsyncEngine):
    # What `alembic revision --autogenerate` would write: it must be nothing,
    # i.e. no missing or extra table, column, type, nullability, foreign key,
    # unique constraint or index.
    async with migrated_engine.connect() as conn:
        diff = await conn.run_sync(_diff)
    assert diff == []


def test_models_cover_the_11_tables():
    assert set(Base.metadata.tables) == {
        "users",
        "pending_registrations",
        "contact_change_requests",
        "user_sessions",
        "session_refresh_tokens",
        "notes",
        "note_checklist_items",
        "note_images",
        "note_versions",
        "labels",
        "note_labels",
    }
