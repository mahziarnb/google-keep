"""Heartbeat file: when the worker loop last ran and when each job last
succeeded (ADR-006, ADR-008). No database table is used (the DDL is locked).

File content (JSON, times are Unix seconds):
    {"started_at": ..., "alive_at": ..., "jobs": {"<name>": ...}, "registered": [...]}
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any


class Heartbeat:
    def __init__(
        self, path: str | Path, job_names: Iterable[str], clock: Callable[[], float] = time.time
    ) -> None:
        self._path = Path(path)
        self._clock = clock
        now = clock()
        self._data: dict[str, Any] = {
            "started_at": now,
            "alive_at": now,
            "jobs": {},
            "registered": sorted(job_names),
        }

    def alive(self) -> None:
        self._data["alive_at"] = self._clock()
        self._write()

    def job_succeeded(self, name: str) -> None:
        self._data["jobs"][name] = self._clock()
        self._write()

    def _write(self) -> None:
        # Write to a temporary file, then rename, so the healthcheck never
        # reads a half-written file.
        self._path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".heartbeat-", dir=self._path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self._data, fh)
            os.replace(tmp, self._path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise


def check_heartbeat(path: str | Path, stale_after: float, now: float | None = None) -> str | None:
    """None if healthy, otherwise a short reason.

    Healthy means the loop is alive and every registered job has succeeded
    within `stale_after` seconds. A job that has not run yet counts from the
    worker's start, so a fresh worker is healthy until its first round is due.
    """
    now = time.time() if now is None else now
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        started = float(data["started_at"])
        alive = float(data["alive_at"])
        jobs = {str(k): float(v) for k, v in data.get("jobs", {}).items()}
        registered = [str(n) for n in data.get("registered", [])]
    except FileNotFoundError:
        return "heartbeat file is missing"
    except (ValueError, KeyError, TypeError, AttributeError):
        return "heartbeat file is unreadable"
    if now - alive > stale_after:
        return "worker loop is stale"
    for name in registered:
        if now - jobs.get(name, started) > stale_after:
            return f"job {name} has not succeeded recently"
    return None
