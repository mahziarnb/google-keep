from typing import Any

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
