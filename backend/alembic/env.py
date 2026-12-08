"""Alembic environment (P2-T01, ADR-004): async engine with asyncpg.

The URL is DATABASE_URL, the same one the app uses (the app role, not the
superuser). Tests pass an open connection in config.attributes["connection"]
instead, so they can run migrations inside their own transaction.
"""

import asyncio
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy.engine import Connection

from app.db import make_engine
from app.models import Base

config = context.config
target_metadata = Base.metadata

if config.config_file_name is not None and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name, disable_existing_loggers=False)


def run_with_connection(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_with_new_engine() -> None:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL is not set")
    engine = make_engine(url)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run_with_connection)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    raise SystemExit("offline (--sql) mode is not used in this project")

given = config.attributes.get("connection")
if given is not None:
    run_with_connection(given)
else:
    asyncio.run(run_with_new_engine())
