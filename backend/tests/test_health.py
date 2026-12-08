"""GET /api/health (ADR-008, NFR-002 groundwork)."""

import pytest

from app.main import create_app
from tests.helpers import make_settings

pytestmark = pytest.mark.anyio


async def test_health_ok(client_for, test_database_url):
    app = create_app(make_settings(database_url=test_database_url))
    response = await client_for(app).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_health_db_down(client_for):
    app = create_app(make_settings())  # unreachable database
    response = await client_for(app).get("/api/health")
    assert response.status_code == 503
    assert response.json() == {"code": "DATABASE_UNAVAILABLE", "detail": None}


async def test_health_route_has_api_prefix(client_for):
    app = create_app(make_settings())
    response = await client_for(app).get("/health")
    assert response.status_code == 404
