"""Worker settings read from the environment (ADR-006, ADR-008).

Kept apart from app.settings so the healthcheck can run without the full
application configuration.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

DEFAULT_INTERVAL_SECONDS = 900  # 15 minutes (ADR-006)
DEFAULT_HEARTBEAT_FILE = "/tmp/worker-heartbeat.json"
# Extra time on top of 2 x interval before the heartbeat counts as stale.
HEALTH_MARGIN_SECONDS = 60


class WorkerConfigError(ValueError):
    """Raised when a WORKER_* value is invalid."""


@dataclass(frozen=True)
class WorkerConfig:
    interval_seconds: int = DEFAULT_INTERVAL_SECONDS
    heartbeat_file: str = DEFAULT_HEARTBEAT_FILE

    @property
    def stale_after_seconds(self) -> int:
        """A heartbeat older than this means the worker is unhealthy (ADR-008)."""
        return 2 * self.interval_seconds + HEALTH_MARGIN_SECONDS

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> WorkerConfig:
        env = os.environ if env is None else env
        raw = env.get("WORKER_INTERVAL_SECONDS", "").strip()
        interval = DEFAULT_INTERVAL_SECONDS
        if raw:
            try:
                interval = int(raw)
            except ValueError:
                raise WorkerConfigError("WORKER_INTERVAL_SECONDS must be a whole number") from None
            if interval < 1:
                raise WorkerConfigError("WORKER_INTERVAL_SECONDS must be at least 1")
        heartbeat = env.get("WORKER_HEARTBEAT_FILE", "").strip() or DEFAULT_HEARTBEAT_FILE
        return cls(interval_seconds=interval, heartbeat_file=heartbeat)
