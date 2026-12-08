"""GET /api/health (ADR-008): 200 when the database answers SELECT 1, else 503.

No authentication, no rate limit, no sensitive data.
"""

import asyncio
import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

logger = logging.getLogger(__name__)

router = APIRouter()

# Upper bound for the whole check, including a slow query.
HEALTH_TIMEOUT_SECONDS = 5


@router.get("/health")
async def health(request: Request) -> JSONResponse:
    engine = request.app.state.engine
    try:
        async with asyncio.timeout(HEALTH_TIMEOUT_SECONDS):
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
    except Exception:  # any failure means "database unavailable"
        logger.warning("health check: database unavailable", exc_info=True)
        return JSONResponse(
            status_code=503,
            content={"code": "DATABASE_UNAVAILABLE", "detail": None},
        )
    return JSONResponse(status_code=200, content={"status": "ok"})
