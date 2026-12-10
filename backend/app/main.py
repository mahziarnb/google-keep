"""FastAPI app factory.

Run with: uvicorn --factory app.main:create_app
Settings are read from the environment when the app is created, so invalid
production settings stop the process before it serves any request.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.api import (
    auth_recovery,
    auth_register,
    auth_session,
    health,
    labels,
    note_labels,
    notes,
    profile,
    profile_avatar,
    search,
    trash,
)
from app.core.body_limit import BodyLimitMiddleware
from app.core.errors import install_error_handlers
from app.core.ratelimit import RateLimiter
from app.core.request_guard import RequestGuardMiddleware
from app.db import make_engine, make_session_factory
from app.settings import Settings
from app.storage import LocalDiskStorage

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
    app.state.session_factory = make_session_factory(app.state.engine)
    # One in-memory limiter for the process (ADR-007); endpoints use it from P3-T10.
    app.state.rate_limiter = RateLimiter(settings.rate_limits, settings.ratelimit_secret)
    # User files on the shared volume; served only through authenticated endpoints.
    app.state.storage = LocalDiskStorage(settings.storage_root)

    install_error_handlers(app)
    # Upload size limit while the body arrives (design document 4.10).
    app.add_middleware(BodyLimitMiddleware)
    # Origin and Content-Type checks for state-changing requests (CSRF, 3.2).
    # Added last, so it runs first: nothing is read before these pass.
    app.add_middleware(RequestGuardMiddleware, app_origin=settings.app_origin)

    api = APIRouter(prefix=API_PREFIX)
    api.include_router(health.router)
    api.include_router(auth_register.router)
    api.include_router(auth_session.router)
    api.include_router(auth_recovery.router)
    api.include_router(profile.router)
    api.include_router(profile_avatar.router)
    api.include_router(notes.router)
    api.include_router(labels.router)
    api.include_router(note_labels.router)
    api.include_router(search.router)
    api.include_router(trash.router)
    app.include_router(api)
    return app
