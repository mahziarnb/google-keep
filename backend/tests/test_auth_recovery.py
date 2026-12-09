"""Password recovery (P3-T09: FR-008, BR-006, BR-007)."""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.security.cookies import ACCESS_COOKIE, REFRESH_COOKIE, RESET_COOKIE
from app.security.passwords import verify_password
from app.security.tokens import create_reset_token
from tests.test_auth_sessions import (
    ORIGIN,
    _cleared,
    _cookie_header,
    _insert_user,
    _login,
    _me,
    _refresh,
    _session_of,
    _value,
)

pytestmark = pytest.mark.anyio

URL = "/api/auth/password-reset"
NEW_PASSWORD = "new-barg-pass-2"
# make_settings() in tests/helpers.py leaves the reset secret empty.
RESET_SECRET = ""


async def _start(client: httpx.AsyncClient, contact: str = "09123456789") -> httpx.Response:
    return await client.post(URL, json={"contact": contact}, headers={"Origin": ORIGIN})


async def _otp(
    client: httpx.AsyncClient, contact: str = "09123456789", code: str = "123456"
) -> httpx.Response:
    return await client.post(
        f"{URL}/otp", json={"contact": contact, "code": code}, headers={"Origin": ORIGIN}
    )


async def _new_password(
    client: httpx.AsyncClient,
    reset: str | None,
    password: str = NEW_PASSWORD,
    extra_cookies: str = "",
) -> httpx.Response:
    cookies = [c for c in (f"{RESET_COOKIE.name}={reset}" if reset else "", extra_cookies) if c]
    headers = {"Origin": ORIGIN}
    if cookies:
        headers["Cookie"] = "; ".join(cookies)
    return await client.post(f"{URL}/password", json={"password": password}, headers=headers)


async def _hash(db_session: AsyncSession) -> str:
    result = await db_session.execute(
        text("SELECT password_hash FROM users WHERE phone_e164 = '+989123456789'")
    )
    return str(result.scalar_one())


async def _reset_token(client: httpx.AsyncClient) -> str:
    response = await _otp(client)
    assert response.status_code == 200, response.text
    return _value(response, RESET_COOKIE.name)


async def test_fr008_full_recovery_revokes_all_sessions(api_client, db_session):
    await _insert_user(db_session)
    access_a, refresh_a = await _login(api_client)
    access_b, refresh_b = await _login(api_client)

    start = await _start(api_client, "۰۹۱۲۳۴۵۶۷۸۹")
    assert start.status_code == 200
    assert start.json() == {
        "contact_type": "PHONE",
        "contact_value": "+989123456789",
        "next": "otp",
    }
    otp = await _otp(api_client)
    assert otp.json()["next"] == "password"
    header = _cookie_header(otp, RESET_COOKIE.name)
    assert header is not None
    lowered = header.lower()
    assert "httponly" in lowered and "secure" in lowered and "samesite=strict" in lowered
    assert "path=/api/auth/password-reset" in lowered
    assert "max-age=600" in lowered

    response = await _new_password(api_client, _value(otp, RESET_COOKIE.name))
    assert response.status_code == 200, response.text
    assert response.json() == {"next": "login"}
    assert _cleared(response, RESET_COOKIE.name)
    assert verify_password(await _hash(db_session), NEW_PASSWORD)

    # Every session on every device is revoked; the user logs in again.
    for access, refresh in ((access_a, refresh_a), (access_b, refresh_b)):
        assert (await _me(api_client, access)).status_code == 401
        assert (await _refresh(api_client, refresh)).status_code == 401
        assert (await _session_of(db_session, refresh))["revoked_at"] is not None
    login = await api_client.post(
        "/api/auth/login",
        json={"contact": "09123456789", "password": NEW_PASSWORD},
        headers={"Origin": ORIGIN},
    )
    assert login.status_code == 200


def _cookie_attributes(response: httpx.Response) -> list[str]:
    """The reset cookie's attributes without its value."""
    header = _cookie_header(response, RESET_COOKIE.name)
    assert header is not None
    return sorted(part.strip().lower() for part in header.split(";")[1:])


async def _same_answers(client: httpx.AsyncClient, known: str, unknown: str) -> str:
    """Steps 1 and 2 look the same for both contacts; returns the unknown
    contact's (decoy) reset token."""
    starts = [await _start(client, c) for c in (known, unknown)]
    otps = [await _otp(client, c) for c in (known, unknown)]
    for first, second in (starts, otps):
        assert first.status_code == second.status_code == 200
        # Same body apart from the contact the user typed.
        assert first.json().keys() == second.json().keys()
        assert first.json()["next"] == second.json()["next"]
    # Both get a reset cookie with the same flags, lifetime and token shape.
    assert _cookie_attributes(otps[0]) == _cookie_attributes(otps[1])
    real, decoy = (_value(r, RESET_COOKIE.name) for r in otps)
    assert real.count(".") == decoy.count(".") == 2
    return decoy


@pytest.mark.parametrize("unknown", ["09120000000", "nobody@example.com"])
async def test_fr008_unknown_contact_same_answer_no_permission(api_client, db_session, unknown):
    # Owner's decision A-27: no way to tell from status, code, body or cookie
    # whether a contact has an account; an unknown one never gets a token
    # that works.
    await _insert_user(db_session)
    before = await _hash(db_session)
    decoy = await _same_answers(api_client, "09123456789", unknown)
    response = await _new_password(api_client, decoy)
    assert response.status_code == 401
    assert response.json()["code"] == "RESET_TOKEN_INVALID"
    assert await _hash(db_session) == before
    count = await db_session.execute(text("SELECT count(*) FROM users"))
    assert count.scalar_one() == 1


async def test_fr008_pending_registration_is_not_an_account(api_client, db_session):
    # A contact that only has a pending registration is not verified: same
    # answers, and its token is not accepted.
    await _insert_user(db_session)
    await db_session.execute(
        text(
            "INSERT INTO pending_registrations (name, contact_type, contact_value) "
            "VALUES ('نام', 'PHONE', '+989121111111')"
        )
    )
    decoy = await _same_answers(api_client, "09123456789", "09121111111")
    assert (await _new_password(api_client, decoy)).status_code == 401


@pytest.mark.parametrize("code", ["12345", "abcdef", ""])
async def test_fr008_mock_otp_needs_six_digits(api_client, db_session, code):
    await _insert_user(db_session)
    response = await _otp(api_client, code=code)
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_OTP"


async def test_fr008_token_is_single_use(api_client, db_session):
    await _insert_user(db_session)
    reset = await _reset_token(api_client)
    assert (await _new_password(api_client, reset)).status_code == 200
    again = await _new_password(api_client, reset, password="third-pass-3")
    assert again.status_code == 401
    assert again.json()["code"] == "RESET_TOKEN_INVALID"
    assert verify_password(await _hash(db_session), NEW_PASSWORD)


async def test_fr008_token_dies_when_password_changes(api_client, db_session):
    # The key includes the password hash: a change in the meantime (e.g. a
    # password change on another device) invalidates the token.
    await _insert_user(db_session)
    reset = await _reset_token(api_client)
    await db_session.execute(
        text("UPDATE users SET password_hash = 'changed' WHERE phone_e164 = '+989123456789'")
    )
    response = await _new_password(api_client, reset)
    assert response.status_code == 401
    assert _cleared(response, RESET_COOKIE.name)


async def test_fr008_expired_or_forged_token(api_client, db_session):
    user_id = await _insert_user(db_session)
    password_hash = await _hash(db_session)
    expired = create_reset_token(
        RESET_SECRET,
        user_id,
        password_hash,
        "+989123456789",
        now=datetime.now(UTC) - timedelta(minutes=11),
    )
    forged = create_reset_token("other-secret", user_id, password_hash, "+989123456789")
    other_user = create_reset_token(RESET_SECRET, uuid.uuid4(), password_hash, "+989123456789")
    for token in (expired, forged, other_user, "garbage", None):
        response = await _new_password(api_client, token)
        assert response.status_code == 401, token
        assert response.json()["code"] == "RESET_TOKEN_INVALID"
    assert await _hash(db_session) == password_hash


async def test_fr008_new_password_policy(api_client, db_session):
    await _insert_user(db_session)
    reset = await _reset_token(api_client)
    response = await _new_password(api_client, reset, password="12345678")
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_PASSWORD"
    # The token still works for a valid password.
    assert (await _new_password(api_client, reset)).status_code == 200


async def test_fr008_clears_auth_cookies_of_the_same_user_only(api_client, db_session):
    await _insert_user(db_session)
    await _insert_user(db_session, phone="+989120000000")
    own_access, _ = await _login(api_client)
    other_access, _ = await _login(api_client, "09120000000")

    # A browser logged in as someone else keeps its cookies.
    reset = await _reset_token(api_client)
    response = await _new_password(
        api_client, reset, extra_cookies=f"{ACCESS_COOKIE.name}={other_access}"
    )
    assert response.status_code == 200
    assert _cookie_header(response, ACCESS_COOKIE.name) is None
    assert (await _me(api_client, other_access)).status_code == 200

    # The same user's browser loses its (already revoked) cookies.
    reset = await _reset_token(api_client)
    response = await _new_password(
        api_client,
        reset,
        password="third-pass-3",
        extra_cookies=f"{ACCESS_COOKIE.name}={own_access}",
    )
    assert response.status_code == 200
    assert _cleared(response, ACCESS_COOKIE.name)
    assert _cleared(response, REFRESH_COOKIE.name)


async def test_fr008_requires_origin(api_client, db_session):
    await _insert_user(db_session)
    response = await api_client.post(URL, json={"contact": "09123456789"})
    assert response.status_code == 403
