"""FastAPI app factory.

Run with: uvicorn --factory app.main:create_app
Settings are read from the environment when the app is created, so invalid
production settings stop the process before it serves any request.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.api import health
from app.db import make_engine
from app.settings import Settings

# All routes live under /api; Caddy proxies /api without stripping it (ADR-003).
API_PREFIX = "/api"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        yield
        await app.state.engine.dispose()

    # API docs only in development (ADR-002).
    dev = settings.is_development
    app = FastAPI(
        title="Barg API",
        lifespan=lifespan,
        docs_url=f"{API_PREFIX}/docs" if dev else None,
        openapi_url=f"{API_PREFIX}/openapi.json" if dev else None,
        redoc_url=None,
    )
    app.state.settings = settings
    app.state.engine = make_engine(settings.database_url)

    api = APIRouter(prefix=API_PREFIX)
    api.include_router(health.router)
    app.include_router(api)
    return app
