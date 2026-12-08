"""Docker healthcheck for the worker: `python -m app.worker.healthcheck` (ADR-008).

Exit code 0 when the heartbeat file shows a live loop and every job has
succeeded within 2 x WORKER_INTERVAL_SECONDS plus a small margin; 1 otherwise.
"""

from __future__ import annotations

import sys

from app.worker.config import WorkerConfig, WorkerConfigError
from app.worker.heartbeat import check_heartbeat


def main() -> int:
    try:
        config = WorkerConfig.from_env()
    except WorkerConfigError as exc:
        print(f"unhealthy: {exc}")
        return 1
    reason = check_heartbeat(config.heartbeat_file, config.stale_after_seconds)
    if reason:
        print(f"unhealthy: {reason}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
