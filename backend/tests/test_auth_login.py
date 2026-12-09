"""Login and session creation (P3-T05: FR-004, BR-007)."""

from datetime import timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.security.cookies import ACCESS_COOKIE, REFRESH_COOKIE, REGISTRATION_COOKIE
from app.security.passwords import hash_password
from app.security.tokens import decode_access_token, token_hash

pytestmark = pytest.mark.anyio

ORIGIN = "https://localhost"
HEADERS = {"Origin": ORIGIN, "User-Agent": "BargTest/1.0"}
URL = "/api/auth/login"
PASSWORD = "barg-pass-1"
# One real Argon2id hash for the whole module (hashing is slow on purpose).
PASSWORD_HASH = hash_password(PASSWORD)
# make_settings() in tests/helpers.py leaves the JWT secret empty.
JWT_SECRET = ""


async def _insert_user(
    db_session: AsyncSession, email: str | None = None, phone: str | None = None
) -> Any:
    result = await db_session.execute(
        text(
            "INSERT INTO users (name, email, phone_e164, password_hash) "
            "VALUES ('سارا احمدی', :email, :phone, :hash) RETURNING id"
        ),
        {"email": email, "phone": phone, "hash": PASSWORD_HASH},
    )
    return result.scalar_one()


async def _login(
    client: httpx.AsyncClient, contact: str, password: str = PASSWORD
) -> httpx.Response:
    return await client.post(URL, json={"contact": contact, "password": password}, headers=HEADERS)


def _cookie(response: httpx.Response, name: str) -> str:
    found = [h for h in response.headers.get_list("set-cookie") if h.startswith(f"{name}=")]
    assert len(found) == 1, response.headers.get_list("set-cookie")
    return found[0]


def _value(header: str) -> str:
    return header.split(";", 1)[0].split("=", 1)[1]


def _attr(header: str, key: str) -> str | None:
    for part in header.split(";")[1:]:
        name, _, value = part.strip().partition("=")
        if name.lower() == key.lower():
            return value
    return None


async def _sessions(db_session: AsyncSession, user_id: object) -> list[Any]:
    result = await db_session.execute(
        text(
            "SELECT s.session_id, s.user_agent, s.created_at, s.last_used_at, "
            "s.absolute_expires_at, s.revoked_at, t.token_hash, "
            "t.expires_at AS refresh_expires_at, "
            "t.rotated_at, t.revoked_at AS token_revoked_at "
            "FROM user_sessions s JOIN session_refresh_tokens t USING (session_id) "
            "WHERE s.user_id = :u ORDER BY s.created_at"
        ),
        {"u": user_id},
    )
    return list(result.mappings())


async def _session_count(db_session: AsyncSession) -> int:
    return int((await db_session.execute(text("SELECT count(*) FROM user_sessions"))).scalar_one())


# --- FR-004 --------------------------------------------------------------


@pytest.mark.parametrize("contact", ["09123456789", "+989123456789", "۰۹۱۲۳۴۵۶۷۸۹"])
async def test_fr004_login_with_mobile(api_client, db_session, contact):
    user_id = await _insert_user(db_session, phone="+989123456789")
    response = await _login(api_client, contact)
    assert response.status_code == 200, response.text
    assert response.json() == {
        "user": {
            "id": str(user_id),
            "name": "سارا احمدی",
            "email": None,
            "phone": "+989123456789",
        }
    }
    assert len(await _sessions(db_session, user_id)) == 1


async def test_fr004_login_with_email(api_client, db_session):
    user_id = await _insert_user(db_session, email="sara@example.com")
    response = await _login(api_client, "  Sara@Example.COM ")
    assert response.status_code == 200
    assert response.json()["user"]["email"] == "sara@example.com"
    assert len(await _sessions(db_session, user_id)) == 1


async def test_fr004_session_and_cookies(api_client, db_session):
    user_id = await _insert_user(db_session, phone="+989123456789")
    response = await _login(api_client, "09123456789")

    access = _cookie(response, ACCESS_COOKIE.name)
    refresh = _cookie(response, REFRESH_COOKIE.name)
    for header, path in ((access, "/api"), (refresh, "/api/auth")):
        lowered = header.lower()
        assert "httponly" in lowered
        assert "secure" in lowered
        assert "samesite=strict" in lowered
        assert _attr(header, "Path") == path
    # Tokens only in cookies, never in the body (NFR-002).
    assert _value(access) not in response.text
    assert _value(refresh) not in response.text

    [row] = await _sessions(db_session, user_id)
    assert row["user_agent"] == "BargTest/1.0"
    assert row["revoked_at"] is None
    assert row["rotated_at"] is None and row["token_revoked_at"] is None
    # Only the SHA-256 of the refresh token is stored.
    assert row["token_hash"] == token_hash(_value(refresh))
    # The access token names this user and this session.
    claims = decode_access_token(JWT_SECRET, _value(access))
    assert claims.user_id == user_id
    assert claims.session_id == row["session_id"]


async def test_fr004_each_login_is_a_new_session(api_client, db_session):
    # One independent session per device (FR-004 step 3).
    user_id = await _insert_user(db_session, phone="+989123456789")
    first = await _login(api_client, "09123456789")
    second = await _login(api_client, "09123456789")
    assert first.status_code == second.status_code == 200
    rows = await _sessions(db_session, user_id)
    assert len({r["session_id"] for r in rows}) == 2


@pytest.mark.parametrize(
    ("contact", "password"),
    [
        ("09123456789", "wrong-pass-1"),
        ("09123456789", "BARG-PASS-1"),  # case-sensitive (BR-002)
        ("09123456789", " barg-pass-1"),  # never trimmed
        ("09120000000", PASSWORD),  # no such account
        ("nobody@example.com", PASSWORD),
    ],
)
async def test_fr004_failed_login_creates_no_session(api_client, db_session, contact, password):
    await _insert_user(db_session, phone="+989123456789")
    response = await _login(api_client, contact, password)
    assert response.status_code == 401
    # Same answer whether the account exists or not.
    assert response.json() == {"code": "INVALID_CREDENTIALS", "detail": None}
    assert "set-cookie" not in response.headers
    assert await _session_count(db_session) == 0


@pytest.mark.parametrize(
    ("contact", "code"), [("0912", "INVALID_PHONE"), ("sara@", "INVALID_EMAIL")]
)
async def test_fr004_malformed_contact_422(api_client, db_session, contact, code):
    response = await _login(api_client, contact)
    assert response.status_code == 422
    assert response.json()["code"] == code
    assert await _session_count(db_session) == 0


async def test_fr004_requires_origin(api_client, db_session):
    await _insert_user(db_session, phone="+989123456789")
    response = await api_client.post(URL, json={"contact": "09123456789", "password": PASSWORD})
    assert response.status_code == 403
    assert await _session_count(db_session) == 0


async def test_fr004_login_after_registration(api_client, db_session):
    # FR-001 to FR-004 end to end: the new account can log in.
    origin = {"Origin": ORIGIN}
    start = await api_client.post(
        "/api/auth/register",
        json={"name": "علی رضایی", "contact": "ali@example.com"},
        headers=origin,
    )
    otp = await api_client.post(
        f"/api/auth/register/{start.json()['registration_id']}/otp",
        json={"code": "123456"},
        headers=origin,
    )
    token = _value(_cookie(otp, REGISTRATION_COOKIE.name))
    created = await api_client.post(
        "/api/auth/register/password",
        json={"password": PASSWORD},
        headers={**origin, "Cookie": f"{REGISTRATION_COOKIE.name}={token}"},
    )
    assert created.status_code == 201

    response = await _login(api_client, "ali@example.com")
    assert response.status_code == 200
    assert response.json()["user"]["name"] == "علی رضایی"


# --- BR-007 --------------------------------------------------------------


async def test_br007_expiry_values(api_client, db_session):
    user_id = await _insert_user(db_session, phone="+989123456789")
    response = await _login(api_client, "09123456789")
    [row] = await _sessions(db_session, user_id)

    # Session: absolute lifetime of exactly 30 days.
    assert row["absolute_expires_at"] - row["created_at"] == timedelta(days=30)
    assert row["last_used_at"] == row["created_at"]
    # First refresh token: 7 days (same transaction, so the same now()).
    assert row["refresh_expires_at"] - row["created_at"] == timedelta(days=7)
    # Access token: 15 minutes.
    access = _cookie(response, ACCESS_COOKIE.name)
    claims = decode_access_token(JWT_SECRET, _value(access))
    assert _attr(access, "Max-Age") == str(15 * 60)
    refresh_max_age = int(_attr(_cookie(response, REFRESH_COOKIE.name), "Max-Age") or 0)
    assert 7 * 86400 - 60 <= refresh_max_age <= 7 * 86400
    assert claims.session_id == row["session_id"]
