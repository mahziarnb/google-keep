"""P1-T09: worker skeleton (ADR-006, ADR-008)."""

import asyncio
import json
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db import make_session_factory
from app.storage import LocalDiskStorage
from app.worker import healthcheck
from app.worker.config import HEALTH_MARGIN_SECONDS, WorkerConfig, WorkerConfigError
from app.worker.heartbeat import Heartbeat, check_heartbeat
from app.worker.jobs import JOBS, Job, JobContext
from app.worker.runner import WORKER_LOCK_KEY, make_lock_engine, run_forever, run_round

from .helpers import make_settings

pytestmark = pytest.mark.anyio


@pytest.fixture
async def lock_engine(test_database_url: str) -> AsyncIterator[AsyncEngine]:
    engine = make_lock_engine(test_database_url)
    yield engine
    await engine.dispose()


@pytest.fixture
def ctx(test_engine: AsyncEngine, test_database_url: str, tmp_path: Path) -> JobContext:
    return JobContext(
        settings=make_settings(database_url=test_database_url),
        engine=test_engine,
        session_factory=make_session_factory(test_engine),
        storage=LocalDiskStorage(tmp_path / "storage"),
    )


async def lock_is_free(url: str) -> bool:
    """Try the lock from a separate database session, and give it back."""
    engine = make_lock_engine(url)
    try:
        async with engine.connect() as conn:
            got = await conn.scalar(text("SELECT pg_try_advisory_lock(:k)"), {"k": WORKER_LOCK_KEY})
            if got:
                await conn.scalar(text("SELECT pg_advisory_unlock(:k)"), {"k": WORKER_LOCK_KEY})
            return bool(got)
    finally:
        await engine.dispose()


def test_worker_registers_the_jobs_in_order() -> None:
    """P7-T04 (ADR-006): the trash goes before the orphan sweep."""
    assert [job.name for job in JOBS] == [
        "purge_trash",
        "purge_pending_registrations",
        "purge_contact_change_requests",
        "purge_expired_sessions",
        "sweep_orphan_files",
    ]


async def test_worker_single_lock(
    lock_engine: AsyncEngine, ctx: JobContext, tmp_path: Path, test_database_url: str
) -> None:
    """Two workers at once: only one runs the round."""
    started = asyncio.Event()
    release = asyncio.Event()
    runs: list[str] = []

    async def slow(_: JobContext) -> None:
        runs.append("slow")
        started.set()
        await release.wait()

    hb = Heartbeat(tmp_path / "hb1.json", ["slow"])
    first = asyncio.create_task(run_round(lock_engine, [Job("slow", slow)], ctx, hb))
    await asyncio.wait_for(started.wait(), 10)

    # A second worker with its own engine (its own database session).
    other_engine = make_lock_engine(test_database_url)
    try:
        hb2 = Heartbeat(tmp_path / "hb2.json", ["slow"])
        ran = await run_round(other_engine, [Job("slow", slow)], ctx, hb2)
    finally:
        await other_engine.dispose()
    assert ran is False
    assert runs == ["slow"]

    release.set()
    assert await first is True
    assert await lock_is_free(test_database_url)


async def test_worker_lock_released_on_error(
    lock_engine: AsyncEngine, ctx: JobContext, tmp_path: Path, test_database_url: str
) -> None:
    calls: list[str] = []

    async def broken(_: JobContext) -> None:
        calls.append("broken")
        raise RuntimeError("job failed")

    async def ok(_: JobContext) -> None:
        calls.append("ok")

    hb = Heartbeat(tmp_path / "hb.json", ["broken", "ok"])
    assert await run_round(lock_engine, [Job("broken", broken), Job("ok", ok)], ctx, hb)
    # The failing job does not stop the next one, and only "ok" is recorded.
    assert calls == ["broken", "ok"]
    data = json.loads((tmp_path / "hb.json").read_text())
    assert set(data["jobs"]) == {"ok"}
    assert await lock_is_free(test_database_url)


async def test_worker_lock_released_on_cancel(
    lock_engine: AsyncEngine, ctx: JobContext, tmp_path: Path, test_database_url: str
) -> None:
    started = asyncio.Event()

    async def forever(_: JobContext) -> None:
        started.set()
        await asyncio.Event().wait()

    hb = Heartbeat(tmp_path / "hb.json", ["forever"])
    task = asyncio.create_task(run_round(lock_engine, [Job("forever", forever)], ctx, hb))
    await asyncio.wait_for(started.wait(), 10)
    assert not await lock_is_free(test_database_url)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert await lock_is_free(test_database_url)


async def test_worker_loop_runs_and_stops(
    lock_engine: AsyncEngine, ctx: JobContext, tmp_path: Path
) -> None:
    rounds: list[int] = []
    stop = asyncio.Event()

    async def count(_: JobContext) -> None:
        rounds.append(1)
        if len(rounds) == 3:
            stop.set()

    hb_path = tmp_path / "hb.json"
    hb = Heartbeat(hb_path, ["count"])
    await asyncio.wait_for(run_forever(lock_engine, [Job("count", count)], ctx, hb, 0.01, stop), 10)
    assert len(rounds) == 3
    assert check_heartbeat(hb_path, stale_after=60) is None


async def test_worker_loop_survives_database_outage(ctx: JobContext, tmp_path: Path) -> None:
    """An unreachable database fails the round, not the worker."""
    bad = make_lock_engine("postgresql+asyncpg://barg:barg@127.0.0.1:1/barg")
    stop = asyncio.Event()
    hb = Heartbeat(tmp_path / "hb.json", [])
    loop_task = asyncio.create_task(run_forever(bad, [], ctx, hb, 0.01, stop))
    await asyncio.sleep(0.3)
    assert not loop_task.done()
    stop.set()
    await asyncio.wait_for(loop_task, 10)
    await bad.dispose()


# --- heartbeat and healthcheck ---------------------------------------------


def test_worker_healthcheck_stale(tmp_path: Path) -> None:
    now = [1000.0]
    path = tmp_path / "hb.json"
    hb = Heartbeat(path, ["purge"], clock=lambda: now[0])
    hb.alive()
    stale_after = 2 * 900 + HEALTH_MARGIN_SECONDS

    # Fresh worker: healthy until its first round is due.
    assert check_heartbeat(path, stale_after, now=1000 + stale_after) is None
    # The job never succeeded and the start is too long ago.
    assert check_heartbeat(path, stale_after, now=1001 + stale_after) is not None

    now[0] = 5000.0
    hb.alive()
    hb.job_succeeded("purge")
    assert check_heartbeat(path, stale_after, now=5000 + stale_after) is None
    assert "loop" in (check_heartbeat(path, stale_after, now=5001 + stale_after) or "")

    # Loop alive but the job keeps failing: unhealthy.
    now[0] = 5000.0 + stale_after
    hb.alive()
    reason = check_heartbeat(path, stale_after, now=5001 + stale_after)
    assert reason == "job purge has not succeeded recently"


def test_worker_healthcheck_missing_or_broken_file(tmp_path: Path) -> None:
    assert check_heartbeat(tmp_path / "none.json", 60) == "heartbeat file is missing"
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    assert check_heartbeat(bad, 60) == "heartbeat file is unreadable"
    bad.write_text("[]")
    assert check_heartbeat(bad, 60) == "heartbeat file is unreadable"


def test_worker_healthcheck_exit_code(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "hb.json"
    monkeypatch.setenv("WORKER_HEARTBEAT_FILE", str(path))
    monkeypatch.setenv("WORKER_INTERVAL_SECONDS", "900")
    assert healthcheck.main() == 1
    Heartbeat(path, []).alive()
    assert healthcheck.main() == 0
    monkeypatch.setenv("WORKER_INTERVAL_SECONDS", "zero")
    assert healthcheck.main() == 1


def test_worker_config() -> None:
    assert WorkerConfig.from_env({}) == WorkerConfig(900, "/tmp/worker-heartbeat.json")
    config = WorkerConfig.from_env(
        {"WORKER_INTERVAL_SECONDS": "60", "WORKER_HEARTBEAT_FILE": "/x/hb.json"}
    )
    assert config.interval_seconds == 60
    assert config.heartbeat_file == "/x/hb.json"
    assert config.stale_after_seconds == 2 * 60 + HEALTH_MARGIN_SECONDS
    for bad in ("0", "-5", "abc", "1.5"):
        with pytest.raises(WorkerConfigError):
            WorkerConfig.from_env({"WORKER_INTERVAL_SECONDS": bad})


def test_worker_lock_key_fits_bigint() -> None:
    assert 0 < WORKER_LOCK_KEY < 2**63
