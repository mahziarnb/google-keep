"""Shared backend core (P1-T05): error format, CSRF checks, digits, DB session.

Design document 3.2 (Origin and Content-Type), ADR-013 (error format, digits).
A test-only router is added to the app here; the real app has no such routes.
"""

import httpx
import pytest
from fastapi import APIRouter, Depends, FastAPI, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.digits import normalize_digits
from app.core.errors import AppError
from app.db import get_session
from app.main import create_app
from tests.helpers import make_settings

ORIGIN = "https://localhost"
JSON = {"Origin": ORIGIN, "Content-Type": "application/json"}


class Item(BaseModel):
    name: str
    count: int


def build_app(**settings) -> FastAPI:
    app = create_app(make_settings(**settings))
    router = APIRouter(prefix="/api/_test")

    @router.post("/items")
    async def create_item(item: Item) -> dict:
        return {"name": item.name, "count": item.count}

    @router.post("/upload")
    async def upload(request: Request) -> dict:
        return {"bytes": len(await request.body())}

    @router.delete("/items/1")
    async def delete_item() -> dict:
        return {"deleted": True}

    @router.get("/conflict")
    async def conflict() -> dict:
        raise AppError(409, "VERSION_CONFLICT", {"current_version": 7})

    @router.get("/boom")
    async def boom() -> dict:
        raise RuntimeError("secret internal detail")

    @router.get("/db")
    async def db(session: AsyncSession = Depends(get_session)) -> dict:
        return {"value": (await session.execute(text("SELECT 41 + 1"))).scalar_one()}

    app.include_router(router)
    return app


@pytest.fixture
async def client(client_for):
    return client_for(build_app())


# --- Origin check (403 ORIGIN_MISMATCH) ---


@pytest.mark.anyio
@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
async def test_origin_mismatch_403(client, method):
    response = await client.request(
        method,
        "/api/_test/items",
        headers={"Origin": "https://evil.example", "Content-Type": "application/json"},
        content="{}",
    )
    assert response.status_code == 403
    assert response.json() == {"code": "ORIGIN_MISMATCH", "detail": None}


@pytest.mark.anyio
async def test_origin_missing_403(client):
    response = await client.post("/api/_test/items", json={"name": "a", "count": 1})
    assert response.status_code == 403
    assert response.json()["code"] == "ORIGIN_MISMATCH"


@pytest.mark.anyio
@pytest.mark.parametrize("origin", ["https://localhost:8443", "http://localhost", "null"])
async def test_origin_must_match_exactly(client, origin):
    response = await client.post(
        "/api/_test/items", headers={"Origin": origin}, json={"name": "a", "count": 1}
    )
    assert response.status_code == 403


@pytest.mark.anyio
async def test_origin_match_passes(client):
    response = await client.post(
        "/api/_test/items", headers={"Origin": ORIGIN}, json={"name": "a", "count": 1}
    )
    assert response.status_code == 200
    assert response.json() == {"name": "a", "count": 1}


@pytest.mark.anyio
async def test_get_is_not_checked(client):
    # No Origin and no Content-Type: safe methods pass untouched.
    assert (await client.get("/api/health")).status_code in (200, 503)
    assert (await client.get("/api/_test/conflict")).status_code == 409


# --- Content-Type check (415) ---


@pytest.mark.anyio
@pytest.mark.parametrize(
    "content_type",
    ["text/plain", "application/x-www-form-urlencoded", "application/xml", ""],
)
async def test_content_type_415(client, content_type):
    response = await client.post(
        "/api/_test/items",
        headers={"Origin": ORIGIN, "Content-Type": content_type},
        content=b'{"name":"a","count":1}',
    )
    assert response.status_code == 415
    assert response.json() == {"code": "UNSUPPORTED_MEDIA_TYPE", "detail": None}


@pytest.mark.anyio
async def test_content_type_body_without_header_415(client):
    response = await client.post("/api/_test/upload", headers={"Origin": ORIGIN}, content=b"raw")
    assert response.status_code == 415


@pytest.mark.anyio
async def test_content_type_json_with_charset_passes(client):
    response = await client.post(
        "/api/_test/items",
        headers={"Origin": ORIGIN, "Content-Type": "Application/JSON; charset=utf-8"},
        content=b'{"name":"a","count":1}',
    )
    assert response.status_code == 200


@pytest.mark.anyio
async def test_content_type_multipart_passes(client):
    response = await client.post(
        "/api/_test/upload",
        headers={"Origin": ORIGIN},
        files={"file": ("a.png", b"\x89PNG", "image/png")},
    )
    assert response.status_code == 200


@pytest.mark.anyio
async def test_bodyless_delete_passes(client):
    response = await client.delete("/api/_test/items/1", headers={"Origin": ORIGIN})
    assert response.status_code == 200


# --- Error format {code, detail} (ADR-013) ---


@pytest.mark.anyio
async def test_error_format(client):
    response = await client.get("/api/_test/conflict")
    assert response.status_code == 409
    assert response.json() == {"code": "VERSION_CONFLICT", "detail": {"current_version": 7}}


@pytest.mark.anyio
async def test_error_format_not_found(client):
    response = await client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"code": "NOT_FOUND", "detail": None}


@pytest.mark.anyio
async def test_error_format_method_not_allowed(client):
    response = await client.get("/api/_test/items")
    assert response.status_code == 405
    assert response.json() == {"code": "METHOD_NOT_ALLOWED", "detail": None}


@pytest.mark.anyio
async def test_error_format_validation_422(client):
    response = await client.post(
        "/api/_test/items", headers=JSON, content=b'{"name":"a","count":"secret-value"}'
    )
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["detail"] == {"fields": [{"loc": ["body", "count"], "type": "int_parsing"}]}
    assert "secret-value" not in response.text  # input is not echoed back


@pytest.mark.anyio
async def test_error_format_500_hides_internals(client_for):
    app = build_app()
    client = client_for(app)
    # Let the app answer the 500 itself instead of re-raising into the test.
    client._transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    response = await client.get("/api/_test/boom")
    assert response.status_code == 500
    assert response.json() == {"code": "INTERNAL_ERROR", "detail": None}
    assert "secret internal detail" not in response.text


# --- Digits (ADR-013) ---


def test_normalize_digits():
    assert normalize_digits("۰۱۲۳۴۵۶۷۸۹") == "0123456789"
    assert normalize_digits("٠١٢٣٤٥٦٧٨٩") == "0123456789"
    assert normalize_digits("۰۹۱۲٣٤٥abc 6") == "0912345abc 6"
    assert normalize_digits("") == ""
    assert normalize_digits("سلام") == "سلام"


# --- Database session dependency ---


@pytest.mark.anyio
async def test_db_session_dependency(client_for, test_database_url):
    client = client_for(build_app(database_url=test_database_url))
    response = await client.get("/api/_test/db")
    assert response.status_code == 200
    assert response.json() == {"value": 42}
