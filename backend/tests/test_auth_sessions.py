"""Session check on every request and refresh-token rotation.

P3-T06: FR-005, NFR-003, NFR-010.
P3-T07: FR-005, NFR-004, NFR-007, BR-007, UC-004.
"""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.main import create_app
from app.security.cookies import ACCESS_COOKIE, REFRESH_COOKIE
from app.security.passwords import hash_password
from app.security.tokens import create_access_token, token_hash
from app.services.auth_session import refresh_session
from tests.helpers import make_settings

pytestmark = pytest.mark.anyio

ORIGIN = "https://localhost"
PASSWORD = "barg-pass-1"
PASSWORD_HASH = hash_password(PASSWORD)
# make_settings() in tests/helpers.py leaves the JWT secret empty.
JWT_SECRET = ""


# --- helpers -------------------------------------------------------------


async def _insert_user(db_session: AsyncSession, phone: str = "+989123456789") -> uuid.UUID:
    result = await db_session.execute(
        text(
            "INSERT INTO users (name, phone_e164, password_hash) "
            "VALUES ('سارا احمدی', :phone, :hash) RETURNING id"
        ),
        {"phone": phone, "hash": PASSWORD_HASH},
    )
    return uuid.UUID(str(result.scalar_one()))


def _cookie_header(response: httpx.Response, name: str) -> str | None:
    for header in response.headers.get_list("set-cookie"):
        if header.startswith(f"{name}="):
            return header
    return None


def _value(response: httpx.Response, name: str) -> str:
    header = _cookie_header(response, name)
    assert header is not None, response.headers.get_list("set-cookie")
    return header.split(";", 1)[0].split("=", 1)[1]


def _cleared(response: httpx.Response, name: str) -> bool:
    header = _cookie_header(response, name)
    return header is not None and (
        header.startswith(f'{name}="";') or "max-age=0" in header.lower()
    )


async def _login(client: httpx.AsyncClient, phone: str = "09123456789") -> tuple[str, str]:
    """Log in; return (access token, refresh token)."""
    response = await client.post(
        "/api/auth/login",
        json={"contact": phone, "password": PASSWORD},
        headers={"Origin": ORIGIN},
    )
    assert response.status_code == 200, response.text
    return _value(response, ACCESS_COOKIE.name), _value(response, REFRESH_COOKIE.name)


async def _me(client: httpx.AsyncClient, access: str | None) -> httpx.Response:
    headers = {"Cookie": f"{ACCESS_COOKIE.name}={access}"} if access is not None else {}
    return await client.get("/api/auth/me", headers=headers)


async def _refresh(client: httpx.AsyncClient, refresh: str | None) -> httpx.Response:
    headers = {"Origin": ORIGIN}
    if refresh is not None:
        headers["Cookie"] = f"{REFRESH_COOKIE.name}={refresh}"
    return await client.post("/api/auth/refresh", headers=headers)


async def _session_of(db_session: AsyncSession, refresh: str) -> Any:
    result = await db_session.execute(
        text(
            "SELECT s.* FROM user_sessions s JOIN session_refresh_tokens t USING (session_id) "
            "WHERE t.token_hash = :h"
        ),
        {"h": token_hash(refresh)},
    )
    return result.mappings().one()


async def _token(db_session: AsyncSession, refresh: str) -> Any:
    result = await db_session.execute(
        text("SELECT * FROM session_refresh_tokens WHERE token_hash = :h"),
        {"h": token_hash(refresh)},
    )
    return result.mappings().one()


async def _active_tokens(db: Any, session_id: object) -> int:
    result = await db.execute(
        text(
            "SELECT count(*) FROM session_refresh_tokens WHERE session_id = :s "
            "AND rotated_at IS NULL AND revoked_at IS NULL"
        ),
        {"s": session_id},
    )
    return int(result.scalar_one())


async def _end_session_in_past(db_session: AsyncSession, session_id: object) -> None:
    """Make a session older than 30 days (its absolute end has passed)."""
    await db_session.execute(
        text(
            "UPDATE user_sessions SET created_at = now() - interval '31 days', "
            "absolute_expires_at = now() - interval '1 day' WHERE session_id = :s"
        ),
        {"s": session_id},
    )


# --- P3-T06: session check on every request ------------------------------


async def test_fr005_me_with_valid_session(api_client, db_session):
    user_id = await _insert_user(db_session)
    access, _ = await _login(api_client)
    response = await _me(api_client, access)
    assert response.status_code == 200
    assert response.json() == {
        "user": {
            "id": str(user_id),
            "name": "سارا احمدی",
            "email": None,
            "phone": "+989123456789",
        }
    }


async def test_fr005_revoked_session_401(api_client, db_session):
    # The JWT is still within its 15 minutes, but the session is revoked.
    await _insert_user(db_session)
    access, refresh = await _login(api_client)
    row = await _session_of(db_session, refresh)
    await db_session.execute(
        text("UPDATE user_sessions SET revoked_at = now() WHERE session_id = :s"),
        {"s": row["session_id"]},
    )
    response = await _me(api_client, access)
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


async def test_nfr003_expired_session_401(api_client, db_session):
    # Past the 30-day absolute end: refused on the request itself, without
    # waiting for the worker to delete the row (ADR-006).
    await _insert_user(db_session)
    access, refresh = await _login(api_client)
    await _end_session_in_past(db_session, (await _session_of(db_session, refresh))["session_id"])
    response = await _me(api_client, access)
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


async def test_fr005_only_the_revoked_device_is_logged_out(api_client, db_session):
    # Several devices at once (FR-005): revoking one leaves the other working.
    await _insert_user(db_session)
    access_a, refresh_a = await _login(api_client)
    access_b, _ = await _login(api_client)
    await db_session.execute(
        text("UPDATE user_sessions SET revoked_at = now() WHERE session_id = :s"),
        {"s": (await _session_of(db_session, refresh_a))["session_id"]},
    )
    assert (await _me(api_client, access_a)).status_code == 401
    assert (await _me(api_client, access_b)).status_code == 200


def _expired_token(user_id: uuid.UUID, session_id: uuid.UUID) -> str:
    issued = datetime.now(UTC) - timedelta(minutes=16)
    return create_access_token(JWT_SECRET, user_id, session_id, now=issued)


@pytest.mark.parametrize("kind", ["missing", "garbage", "wrong_secret", "expired"])
async def test_fr005_bad_access_token_401(api_client, db_session, kind):
    user_id = await _insert_user(db_session)
    _, refresh = await _login(api_client)
    session_id = (await _session_of(db_session, refresh))["session_id"]
    token = {
        "missing": None,
        "garbage": "not-a-jwt",
        "wrong_secret": create_access_token("another-secret", user_id, session_id),
        "expired": _expired_token(user_id, session_id),
    }[kind]
    response = await _me(api_client, token)
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


async def test_nfr010_session_of_another_user_401(api_client, db_session):
    # A token whose session belongs to someone else is refused (ownership).
    await _insert_user(db_session)
    other_id = await _insert_user(db_session, phone="+989120000000")
    _, refresh = await _login(api_client)
    session_id = (await _session_of(db_session, refresh))["session_id"]
    forged = create_access_token(JWT_SECRET, other_id, session_id)
    assert (await _me(api_client, forged)).status_code == 401


async def test_fr005_unknown_session_401(api_client, db_session):
    user_id = await _insert_user(db_session)
    token = create_access_token(JWT_SECRET, user_id, uuid.uuid4())
    assert (await _me(api_client, token)).status_code == 401


# --- P3-T07: refresh-token rotation --------------------------------------


async def test_fr005_rotation(api_client, db_session):
    await _insert_user(db_session)
    _, first = await _login(api_client)
    session_row = await _session_of(db_session, first)
    await db_session.execute(
        text(
            "UPDATE user_sessions SET last_used_at = created_at - interval '1 hour' "
            "WHERE session_id = :s"
        ),
        {"s": session_row["session_id"]},
    )

    response = await _refresh(api_client, first)
    assert response.status_code == 204, response.text
    second = _value(response, REFRESH_COOKIE.name)
    access = _value(response, ACCESS_COOKIE.name)
    assert second != first
    assert response.content == b""

    old = await _token(db_session, first)
    new = await _token(db_session, second)
    assert old["rotated_at"] is not None and old["revoked_at"] is None
    assert new["rotated_at"] is None and new["revoked_at"] is None
    assert new["session_id"] == old["session_id"]
    assert await _active_tokens(db_session, old["session_id"]) == 1
    # Sliding expiry: 7 days from the refresh, inside the 30-day session.
    now = (await db_session.execute(text("SELECT now()"))).scalar_one()
    assert new["expires_at"] == now + timedelta(days=7)
    assert (await _session_of(db_session, second))["last_used_at"] == now
    # The new access token is for the same session and works.
    assert (await _me(api_client, access)).status_code == 200
    # And the new refresh token can be rotated again.
    assert (await _refresh(api_client, second)).status_code == 204


async def test_br007_refresh_never_past_session_end(api_client, db_session):
    await _insert_user(db_session)
    _, first = await _login(api_client)
    session_id = (await _session_of(db_session, first))["session_id"]
    # Two days left of the session's 30 days.
    await db_session.execute(
        text(
            "UPDATE user_sessions SET created_at = now() - interval '28 days', "
            "absolute_expires_at = now() + interval '2 days' WHERE session_id = :s"
        ),
        {"s": session_id},
    )
    response = await _refresh(api_client, first)
    assert response.status_code == 204
    new = await _token(db_session, _value(response, REFRESH_COOKIE.name))
    session_row = await _session_of(db_session, first)
    assert new["expires_at"] == session_row["absolute_expires_at"]


async def test_fr005_absolute_30d(api_client, db_session):
    # After 30 days no refresh: 401 and both cookies cleared.
    await _insert_user(db_session)
    _, refresh = await _login(api_client)
    session_id = (await _session_of(db_session, refresh))["session_id"]
    await _end_session_in_past(db_session, session_id)
    response = await _refresh(api_client, refresh)
    assert response.status_code == 401
    assert response.json()["code"] == "LOGIN_REQUIRED"
    assert _cleared(response, ACCESS_COOKIE.name)
    assert _cleared(response, REFRESH_COOKIE.name)
    assert (await _token(db_session, refresh))["rotated_at"] is None


async def test_uc004_reuse_detection(api_client, db_session):
    await _insert_user(db_session)
    _, first = await _login(api_client)
    # Step 1: the client refreshes; token 2 replaces token 1.
    rotated = await _refresh(api_client, first)
    second = _value(rotated, REFRESH_COOKIE.name)
    access = _value(rotated, ACCESS_COOKIE.name)
    assert (await _me(api_client, access)).status_code == 200
    # Step 2: someone sends the used token 1 again.
    response = await _refresh(api_client, first)
    assert response.status_code == 401
    assert response.json()["code"] == "LOGIN_REQUIRED"
    assert _cleared(response, ACCESS_COOKIE.name)
    assert _cleared(response, REFRESH_COOKIE.name)
    # Step 3: the whole session is revoked, and so is token 2.
    session_row = await _session_of(db_session, first)
    assert session_row["revoked_at"] is not None
    assert (await _token(db_session, second))["revoked_at"] is not None
    assert await _active_tokens(db_session, session_row["session_id"]) == 0
    # Expected result: every later request of that session gets 401, even
    # with a still-valid access token, and token 2 cannot refresh either.
    assert (await _me(api_client, access)).status_code == 401
    assert (await _refresh(api_client, second)).status_code == 401


async def test_fr005_expired_refresh_token(api_client, db_session):
    # Unused but expired: 401 REFRESH_EXPIRED, no new token, session stays.
    await _insert_user(db_session)
    access, refresh = await _login(api_client)
    await db_session.execute(
        text(
            "UPDATE session_refresh_tokens SET created_at = now() - interval '8 days', "
            "expires_at = now() - interval '1 day' WHERE token_hash = :h"
        ),
        {"h": token_hash(refresh)},
    )
    response = await _refresh(api_client, refresh)
    assert response.status_code == 401
    assert response.json()["code"] == "REFRESH_EXPIRED"
    assert _cleared(response, REFRESH_COOKIE.name)
    token_row = await _token(db_session, refresh)
    assert token_row["rotated_at"] is None and token_row["revoked_at"] is None
    assert (await _session_of(db_session, refresh))["revoked_at"] is None


@pytest.mark.parametrize("refresh", [None, "", "unknown-token"])
async def test_fr005_missing_or_unknown_refresh_token_401(api_client, refresh):
    response = await _refresh(api_client, refresh)
    assert response.status_code == 401
    assert response.json()["code"] == "LOGIN_REQUIRED"
    assert _cleared(response, ACCESS_COOKIE.name)
    assert _cleared(response, REFRESH_COOKIE.name)


async def test_fr005_refresh_of_revoked_session_401(api_client, db_session):
    await _insert_user(db_session)
    _, refresh = await _login(api_client)
    await db_session.execute(
        text("UPDATE user_sessions SET revoked_at = now() WHERE session_id = :s"),
        {"s": (await _session_of(db_session, refresh))["session_id"]},
    )
    response = await _refresh(api_client, refresh)
    assert response.status_code == 401
    assert (await _token(db_session, refresh))["rotated_at"] is None


async def test_fr005_refresh_requires_origin(api_client, db_session):
    await _insert_user(db_session)
    _, refresh = await _login(api_client)
    response = await api_client.post(
        "/api/auth/refresh", headers={"Cookie": f"{REFRESH_COOKIE.name}={refresh}"}
    )
    assert response.status_code == 403


async def test_nfr007_rotation_atomic(api_client, db_session, monkeypatch):
    # The INSERT of the new token fails after the old one was marked rotated:
    # the whole transaction rolls back and the old token is still the active one.
    await _insert_user(db_session)
    _, refresh = await _login(api_client)
    session_id = (await _session_of(db_session, refresh))["session_id"]

    def failing_add(instance: object) -> None:
        raise RuntimeError("simulated failure")

    monkeypatch.setattr(db_session, "add", failing_add)
    with pytest.raises(RuntimeError):
        await refresh_session(db_session, JWT_SECRET, refresh)
    monkeypatch.undo()

    token_row = await _token(db_session, refresh)
    assert token_row["rotated_at"] is None
    assert await _active_tokens(db_session, session_id) == 1
    # Not counted as reuse: the same token still refreshes normally.
    assert (await _refresh(api_client, refresh)).status_code == 204


async def test_nfr004_concurrent_refresh(
    client_for, migrated_engine: AsyncEngine, test_database_url
):
    # Two refreshes with the same token at the same moment. The session lock
    # runs them one after the other: the first rotates, the second sees a used
    # token. There is never more than one active token, and nothing fails
    # with a 500 (unique index). Strict policy, no grace window (design
    # document 3.1); the client's single-flight refresh avoids this case.
    phone = "+989177777777"
    async with migrated_engine.begin() as conn:
        await conn.execute(
            text("INSERT INTO users (name, phone_e164, password_hash) VALUES ('هم‌زمان', :p, :h)"),
            {"p": phone, "h": PASSWORD_HASH},
        )
    client = client_for(create_app(make_settings(database_url=test_database_url)))
    try:
        _, refresh = await _login(client, phone)
        responses = await asyncio.gather(_refresh(client, refresh), _refresh(client, refresh))
        assert sorted(r.status_code for r in responses) == [204, 401]
        async with migrated_engine.connect() as conn:
            session_id = (
                await conn.execute(
                    text("SELECT session_id FROM session_refresh_tokens WHERE token_hash = :h"),
                    {"h": token_hash(refresh)},
                )
            ).scalar_one()
            assert await _active_tokens(conn, session_id) <= 1
    finally:
        async with migrated_engine.begin() as conn:
            await conn.execute(text("DELETE FROM users WHERE phone_e164 = :p"), {"p": phone})


async def test_nfr004_sequential_refreshes_keep_one_active_token(api_client, db_session):
    await _insert_user(db_session)
    _, refresh = await _login(api_client)
    session_id = (await _session_of(db_session, refresh))["session_id"]
    for _ in range(3):
        response = await _refresh(api_client, refresh)
        assert response.status_code == 204
        refresh = _value(response, REFRESH_COOKIE.name)
        assert await _active_tokens(db_session, session_id) == 1
