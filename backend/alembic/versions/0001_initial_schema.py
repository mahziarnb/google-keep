"""Initial schema: the reference DDL, unchanged (P2-T01, ADR-004).

0001_initial_schema.sql next to this file is a byte-for-byte copy of
docs/noteapp_mvp_postgresql14_ddl.sql (a test checks this). Upgrade runs its
statements in order inside the migration's transaction: pg_trgm, the
normalize_persian_search function, 11 tables and their indexes. Downgrade
removes all of it again, back to an empty database.

Revision ID: 0001
Revises:
Create Date: 2026-12-09
"""

from collections.abc import Sequence
from pathlib import Path

from alembic import op

from app.sqlscript import split_statements

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DDL_FILE = Path(__file__).with_name("0001_initial_schema.sql")

# Children before parents, so every DROP works without CASCADE.
TABLES_DROP_ORDER = (
    "note_labels",
    "labels",
    "note_versions",
    "note_images",
    "note_checklist_items",
    "notes",
    "session_refresh_tokens",
    "user_sessions",
    "contact_change_requests",
    "pending_registrations",
    "users",
)


def upgrade() -> None:
    connection = op.get_bind()
    for statement in split_statements(DDL_FILE.read_text(encoding="utf-8")):
        # Sent to the driver as written: no bind-parameter parsing of ':' or '$'.
        connection.exec_driver_sql(statement)


def downgrade() -> None:
    for table in TABLES_DROP_ORDER:
        op.execute(f"DROP TABLE {table}")
    op.execute("DROP FUNCTION normalize_persian_search(TEXT)")
    op.execute("DROP EXTENSION IF EXISTS pg_trgm")
