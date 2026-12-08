"""Entry point: `python -m app.worker` (ADR-006)."""

from __future__ import annotations

import asyncio
import logging
import signal

from app.db import make_engine, make_session_factory
from app.settings import Settings
from app.storage import LocalDiskStorage
from app.worker.config import WorkerConfig
from app.worker.heartbeat import Heartbeat
from app.worker.jobs import JOBS, JobContext
from app.worker.runner import logger, make_lock_engine, run_forever


async def main() -> None:
    settings = Settings.from_env()
    config = WorkerConfig.from_env()
    engine = make_engine(settings.database_url)
    lock_engine = make_lock_engine(settings.database_url)
    ctx = JobContext(
        settings=settings,
        engine=engine,
        session_factory=make_session_factory(engine),
        storage=LocalDiskStorage(settings.storage_root),
    )
    heartbeat = Heartbeat(config.heartbeat_file, [job.name for job in JOBS])

    # Docker stops the container with SIGTERM: finish the current job, then exit.
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:  # Windows event loop; Docker runs Linux
            pass

    logger.info(
        "worker started: interval=%ss jobs=%s",
        config.interval_seconds,
        ",".join(job.name for job in JOBS) or "none",
    )
    try:
        await run_forever(lock_engine, JOBS, ctx, heartbeat, config.interval_seconds, stop)
    finally:
        await lock_engine.dispose()
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    asyncio.run(main())
