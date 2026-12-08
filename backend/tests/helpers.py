from pathlib import Path
from typing import Any

from alembic import command
from alembic.config import Config
from sqlalchemy.engine import Connection

from app.settings import Settings

# Nothing listens on port 1, so connections are refused at once.
UNREACHABLE_DATABASE_URL = "postgresql+asyncpg://barg:barg@127.0.0.1:1/barg"


def make_settings(**overrides: str) -> Settings:
    values: dict[str, Any] = {
        "app_env": "development",
        "database_url": UNREACHABLE_DATABASE_URL,
        "app_origin": "https://localhost",
        "jwt_secret": "",
        "reset_secret": "",
        "ratelimit_secret": "",
    }
    values.update(overrides)
    return Settings(**values)


BACKEND_DIR = Path(__file__).resolve().parent.parent
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"


def alembic_config(connection: Connection) -> Config:
    """Alembic config that runs on an open connection (see alembic/env.py)."""
    config = Config(str(ALEMBIC_INI))
    config.attributes["connection"] = connection
    config.attributes["configure_logger"] = False
    return config


def run_alembic(connection: Connection, action: str, revision: str) -> None:
    """Run `alembic upgrade|downgrade <revision>` inside the caller's transaction."""
    config = alembic_config(connection)
    if action == "upgrade":
        command.upgrade(config, revision)
    elif action == "downgrade":
        command.downgrade(config, revision)
    else:
        raise ValueError(action)
