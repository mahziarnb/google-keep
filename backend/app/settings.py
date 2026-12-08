"""Application settings, read only from environment variables (ADR-002).

In production the app refuses to start when a secret is empty, too short or
still a placeholder value (fail-fast). In development simple local values are
allowed.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

from app.core.ratelimit import RateLimitConfig, RateLimitConfigError

ENVIRONMENTS = ("development", "production")

# Secrets the app needs (design document §3). Each must be at least
# MIN_SECRET_BYTES long in production.
SECRET_NAMES = ("SERVER_JWT_SECRET", "SERVER_RESET_SECRET", "SERVER_RATELIMIT_SECRET")
MIN_SECRET_BYTES = 32

# Placeholder values that must never reach production. Example config files
# use values starting with "change-me".
PLACEHOLDER_PREFIX = "change-me"
KNOWN_DEFAULTS = frozenset({"secret", "changeme", "password", "dev", "development"})


class SettingsError(RuntimeError):
    """Raised at startup when the configuration is invalid."""


@dataclass(frozen=True)
class Settings:
    app_env: str
    database_url: str
    app_origin: str
    jwt_secret: str
    reset_secret: str
    ratelimit_secret: str
    # Root folder for user files, shared by api and worker (ADR-005).
    storage_root: str = "/app/storage"
    # RATE_LIMIT_* values (design document 3.3); defaults when unset.
    rate_limits: RateLimitConfig = field(default_factory=RateLimitConfig.defaults)

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        env = os.environ if env is None else env

        app_env = env.get("APP_ENV", "production").strip().lower()
        if app_env not in ENVIRONMENTS:
            raise SettingsError(f"APP_ENV must be one of {ENVIRONMENTS}, got {app_env!r}")

        database_url = env.get("DATABASE_URL", "").strip()
        if not database_url:
            raise SettingsError("DATABASE_URL is required")

        # The app's own origin, e.g. https://localhost. State-changing requests
        # must carry exactly this Origin header (design document 3.2).
        app_origin = env.get("APP_ORIGIN", "").strip().rstrip("/")
        if not app_origin.startswith(("https://", "http://")):
            raise SettingsError(
                "APP_ORIGIN must be set to the app's origin, e.g. https://localhost"
            )

        secrets = {name: env.get(name, "") for name in SECRET_NAMES}
        if app_env == "production":
            for name, value in secrets.items():
                _check_production_secret(name, value)

        storage_root = env.get("STORAGE_ROOT", "").strip() or "/app/storage"

        try:
            rate_limits = RateLimitConfig.from_env(env)
        except RateLimitConfigError as exc:
            raise SettingsError(str(exc)) from exc

        return cls(
            app_env=app_env,
            database_url=database_url,
            app_origin=app_origin,
            jwt_secret=secrets["SERVER_JWT_SECRET"],
            reset_secret=secrets["SERVER_RESET_SECRET"],
            ratelimit_secret=secrets["SERVER_RATELIMIT_SECRET"],
            storage_root=storage_root,
            rate_limits=rate_limits,
        )


def _check_production_secret(name: str, value: str) -> None:
    # The error names the variable but never prints its value.
    if not value:
        raise SettingsError(f"{name} is empty")
    if value.lower().startswith(PLACEHOLDER_PREFIX) or value.lower() in KNOWN_DEFAULTS:
        raise SettingsError(f"{name} is still a placeholder value")
    if len(value.encode("utf-8")) < MIN_SECRET_BYTES:
        raise SettingsError(f"{name} must be at least {MIN_SECRET_BYTES} bytes")
