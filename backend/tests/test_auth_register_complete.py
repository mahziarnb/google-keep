"""Mock OTP, continuation cookie and the password step (P3-T04).

FR-003, BR-005, BR-006, NFR-007, UC-001.
"""

import asyncio
import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.core.errors import AppError
from app.main import create_app
from app.security.cookies import REGISTRATION_COOKIE
from app.security.tokens import new_opaque_token, token_hash
from app.services.registration import complete_registration
from tests.helpers import make_settings

pytestmark = pytest.mark.anyio

ORIGIN = "https://localhost"
URL = "/api/auth/register"
PASSWORD = "barg-pass-1"


def _headers(cookie: str | None = None) -> dict[str, str]:
    headers = {"Origin": ORIGIN}
    if cookie is not None:
        # The cookie is Secure, so httpx would not send it to http://test itself.
        headers["Cookie"] = f"{REGISTRATION_COOKIE.name}={cookie}"
    return headers


async def _start(client: httpx.AsyncClient, contact: str = "09123456789") -> str:
    response = await client.post(
        URL, json={"name": "علی رضایی", "contact": contact}, headers=_headers()
    )
    assert response.status_code == 201, response.text
    return str(response.json()["registration_id"])


async def _otp(
    client: httpx.AsyncClient, registration_id: object, code: str = "123456"
) -> httpx.Response:
    return await client.post(
        f"{URL}/{registration_id}/otp", json={"code": code}, headers=_headers()
    )


async def _set_password(
    client: httpx.AsyncClient, cookie: str | None, password: str = PASSWORD
) -> httpx.Response:
    return await client.post(
        f"{URL}/password", json={"password": password}, headers=_headers(cookie)
    )


async def _current(client: httpx.AsyncClient, cookie: str | None) -> httpx.Response:
    headers = {}
    if cookie is not None:
        headers["Cookie"] = f"{REGISTRATION_COOKIE.name}={cookie}"
    return await client.get(f"{URL}/current", headers=headers)


def _set_cookie(response: httpx.Response) -> str:
    """The one Set-Cookie header for the registration cookie."""
    found = [
        h
        for h in response.headers.get_list("set-cookie")
        if h.startswith(f"{REGISTRATION_COOKIE.name}=")
    ]
    assert len(found) == 1, response.headers.get_list("set-cookie")
    return found[0]


def _cookie_value(response: httpx.Response) -> str:
    return _set_cookie(response).split(";", 1)[0].split("=", 1)[1]


def _max_age(set_cookie: str) -> int:
    for part in set_cookie.split(";"):
        key, _, value = part.strip().partition("=")
        if key.lower() == "max-age":
            return int(value)
    raise AssertionError(f"no Max-Age in {set_cookie}")


def _is_cleared(response: httpx.Response) -> bool:
    header = _set_cookie(response)
    return header.startswith(f'{REGISTRATION_COOKIE.name}="";') or _max_age(header) == 0


async def _pending(db_session: AsyncSession, registration_id: object) -> Any:
    result = await db_session.execute(
        text(
            "SELECT status, continuation_token_hash, otp_verified_at, created_at, expires_at "
            "FROM pending_registrations WHERE id = :id"
        ),
        {"id": registration_id},
    )
    return result.mappings().one_or_none()


async def _user(db_session: AsyncSession, column: str, value: str) -> Any:
    result = await db_session.execute(
        text(
            f"SELECT name, email, phone_e164, password_hash, status FROM users WHERE {column} = :v"
        ),
        {"v": value},
    )
    return result.mappings().one_or_none()


async def _age(db_session: AsyncSession, registration_id: object, hours: int) -> None:
    """Move a registration `hours` into the past (its 24-hour window moves too)."""
    await db_session.execute(
        text(
            "UPDATE pending_registrations SET "
            "created_at = created_at - make_interval(hours => :h), "
            "expires_at = expires_at - make_interval(hours => :h) WHERE id = :id"
        ),
        {"h": hours, "id": registration_id},
    )


# --- BR-006: mock OTP ----------------------------------------------------


@pytest.mark.parametrize("code", ["123456", "000000", "987654", "۱۲۳۴۵۶", "٠٩٨٧٦٥"])
async def test_br006_mock_otp(api_client, db_session, code):
    # MVP: any 6-digit code is accepted, in any digit script (ADR-013).
    registration_id = await _start(api_client)
    response = await _otp(api_client, registration_id, code)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "OTP_VERIFIED"
    assert response.json()["next"] == "password"


@pytest.mark.parametrize("code", ["12345", "1234567", "12a456", " 123456", "", "۱۲۳۴۵"])
async def test_br006_mock_otp_rejects_non_six_digits(api_client, db_session, code):
    registration_id = await _start(api_client)
    response = await _otp(api_client, registration_id, code)
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_OTP"
    assert "set-cookie" not in response.headers
    assert (await _pending(db_session, registration_id))["status"] == "PENDING_OTP"


# --- FR-003 steps 1-2: OTP_VERIFIED and the continuation cookie ---------


async def test_fr003_verify_sets_secure_cookie(api_client, db_session):
    registration_id = await _start(api_client)
    await _age(db_session, registration_id, 3)
    response = await _otp(api_client, registration_id)
    assert response.status_code == 200

    header = _set_cookie(response)
    lowered = header.lower()
    assert "httponly" in lowered
    assert "secure" in lowered
    assert "samesite=strict" in lowered
    assert "path=/api/auth/register" in lowered
    # Valid only for what is left of the 24 hours: about 21 hours here.
    assert 21 * 3600 - 60 <= _max_age(header) <= 21 * 3600

    row = await _pending(db_session, registration_id)
    assert row["status"] == "OTP_VERIFIED"
    assert row["otp_verified_at"] is not None
    # Only the SHA-256 of the token is stored; the body never carries it.
    token = _cookie_value(response)
    assert row["continuation_token_hash"] == token_hash(token)
    assert token not in response.text


async def test_fr003_verify_unknown_or_expired_404(api_client, db_session):
    response = await _otp(api_client, uuid.uuid4())
    assert response.status_code == 404
    assert response.json()["code"] == "REGISTRATION_NOT_FOUND"

    registration_id = await _start(api_client)
    await _age(db_session, registration_id, 25)
    response = await _otp(api_client, registration_id)
    assert response.status_code == 404
    assert response.json()["code"] == "REGISTRATION_NOT_FOUND"


async def test_fr003_verify_again_replaces_token(api_client, db_session):
    # Design document 3.4: after a lost cookie, OTP again; the old cookie dies
    # and the deadline does not move (BR-005).
    registration_id = await _start(api_client)
    first = await _otp(api_client, registration_id)
    before = await _pending(db_session, registration_id)
    second = await _otp(api_client, registration_id)
    after = await _pending(db_session, registration_id)

    assert second.status_code == 200
    assert _cookie_value(first) != _cookie_value(second)
    assert after["continuation_token_hash"] == token_hash(_cookie_value(second))
    assert after["expires_at"] == before["expires_at"]
    assert after["otp_verified_at"] == before["otp_verified_at"]
    assert (await _current(api_client, _cookie_value(first))).status_code == 401
    assert (await _current(api_client, _cookie_value(second))).status_code == 200


async def test_fr003_verify_requires_origin(api_client):
    registration_id = await _start(api_client)
    response = await api_client.post(f"{URL}/{registration_id}/otp", json={"code": "123456"})
    assert response.status_code == 403
    assert response.json()["code"] == "ORIGIN_MISMATCH"


# --- FR-003 step 3: back with the cookie --------------------------------


async def test_fr003_current_with_cookie_goes_to_password(api_client, db_session):
    registration_id = await _start(api_client)
    cookie = _cookie_value(await _otp(api_client, registration_id))
    response = await _current(api_client, cookie)
    assert response.status_code == 200
    assert response.json()["registration_id"] == registration_id
    assert response.json()["next"] == "password"


@pytest.mark.parametrize("cookie", [None, "", "not-a-real-token"])
async def test_fr003_current_without_valid_cookie_401(api_client, cookie):
    response = await _current(api_client, cookie)
    assert response.status_code == 401
    assert response.json()["code"] == "REGISTRATION_TOKEN_INVALID"
    assert _is_cleared(response)


async def test_br005_expiry_invalidates_cookie_and_record(api_client, db_session):
    registration_id = await _start(api_client)
    cookie = _cookie_value(await _otp(api_client, registration_id))
    await _age(db_session, registration_id, 24)

    current = await _current(api_client, cookie)
    assert current.status_code == 401
    assert current.json()["code"] == "REGISTRATION_TOKEN_INVALID"

    response = await _set_password(api_client, cookie)
    assert response.status_code == 401
    assert response.json()["code"] == "REGISTRATION_TOKEN_INVALID"
    assert _is_cleared(response)
    assert await _user(db_session, "phone_e164", "+989123456789") is None


# --- FR-003 step 4: password and account --------------------------------


async def test_uc001_flow(api_client, db_session):
    # Step 1: name and local mobile number.
    registration_id = await _start(api_client, contact="09123456789")
    # Step 2: mock OTP; the continuation cookie is set.
    cookie = _cookie_value(await _otp(api_client, registration_id, "۴۸۲۹۱۷"))
    # Step 3: the browser is closed; 3 hours later the cookie still leads to
    # the password step without another OTP.
    await _age(db_session, registration_id, 3)
    current = await _current(api_client, cookie)
    assert current.status_code == 200
    assert current.json()["next"] == "password"
    # Step 4: a valid password makes the account ACTIVE.
    response = await _set_password(api_client, cookie)
    assert response.status_code == 201, response.text
    assert response.json() == {
        "name": "علی رضایی",
        "contact_type": "PHONE",
        "contact_value": "+989123456789",
        "next": "login",
    }

    user = await _user(db_session, "phone_e164", "+989123456789")
    assert user["status"] == "ACTIVE"
    assert user["name"] == "علی رضایی"
    assert user["email"] is None
    # Expected result: pending row and continuation cookie are both gone.
    assert await _pending(db_session, registration_id) is None
    assert _is_cleared(response)
    # The same cookie cannot create a second account.
    again = await _set_password(api_client, cookie)
    assert again.status_code == 401
    # A new registration for the same number is now an existing account.
    restart = await api_client.post(
        URL, json={"name": "علی رضایی", "contact": "09123456789"}, headers=_headers()
    )
    assert restart.status_code == 409
    assert restart.json()["code"] == "ACCOUNT_EXISTS"


async def test_fr003_email_account(api_client, db_session):
    registration_id = await _start(api_client, contact="Ali.Rezaei@Example.com")
    cookie = _cookie_value(await _otp(api_client, registration_id))
    response = await _set_password(api_client, cookie)
    assert response.status_code == 201
    assert response.json()["contact_type"] == "EMAIL"
    user = await _user(db_session, "email", "ali.rezaei@example.com")
    assert user["phone_e164"] is None


async def test_fr003_password_is_hashed_with_argon2id(api_client, db_session):
    registration_id = await _start(api_client)
    cookie = _cookie_value(await _otp(api_client, registration_id))
    await _set_password(api_client, cookie)
    user = await _user(db_session, "phone_e164", "+989123456789")
    assert user["password_hash"].startswith("$argon2id$")
    assert PASSWORD not in user["password_hash"]


@pytest.mark.parametrize("password", ["short1a", "12345678", "x" * 65])
async def test_fr003_password_policy_422(api_client, db_session, password):
    registration_id = await _start(api_client)
    cookie = _cookie_value(await _otp(api_client, registration_id))
    response = await _set_password(api_client, cookie, password)
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_PASSWORD"
    # Nothing changed: the user can try another password with the same cookie.
    assert (await _pending(db_session, registration_id))["status"] == "OTP_VERIFIED"
    assert (await _set_password(api_client, cookie)).status_code == 201


async def test_fr003_password_without_cookie_401(api_client, db_session):
    registration_id = await _start(api_client)
    await _otp(api_client, registration_id)
    response = await _set_password(api_client, None)
    assert response.status_code == 401
    assert response.json()["code"] == "REGISTRATION_TOKEN_INVALID"
    assert (await _pending(db_session, registration_id)) is not None


async def test_fr003_password_before_otp_401(api_client, db_session):
    # A PENDING_OTP row has no token; a made-up cookie never matches it.
    await _start(api_client)
    response = await _set_password(api_client, new_opaque_token())
    assert response.status_code == 401


async def test_fr003_password_requires_origin(api_client):
    response = await api_client.post(f"{URL}/password", json={"password": PASSWORD})
    assert response.status_code == 403


async def test_fr003_contact_taken_meanwhile_409(api_client, db_session):
    # Design document 3.4: another account got the number (e.g. through a
    # profile contact change) after the OTP step. The final INSERT hits the
    # UNIQUE constraint; the answer is 409 and the pending row is removed.
    registration_id = await _start(api_client)
    cookie = _cookie_value(await _otp(api_client, registration_id))
    await db_session.execute(
        text(
            "INSERT INTO users (name, phone_e164, password_hash) "
            "VALUES ('کاربر دیگر', '+989123456789', 'x')"
        )
    )
    response = await _set_password(api_client, cookie)
    assert response.status_code == 409
    assert response.json()["code"] == "CONTACT_TAKEN"
    assert _is_cleared(response)
    assert await _pending(db_session, registration_id) is None
    assert (await _user(db_session, "phone_e164", "+989123456789"))["name"] == "کاربر دیگر"


# --- NFR-007: atomic account creation ------------------------------------


async def test_nfr007_register_atomic(api_client, db_session, monkeypatch):
    # The DELETE of the pending row fails after the user INSERT: the whole
    # transaction rolls back, so there is no account and the row stays.
    registration_id = await _start(api_client)
    cookie = _cookie_value(await _otp(api_client, registration_id))

    async def failing_delete(instance: object) -> None:
        raise RuntimeError("simulated failure")

    monkeypatch.setattr(db_session, "delete", failing_delete)
    with pytest.raises(RuntimeError):
        await complete_registration(db_session, cookie, PASSWORD)
    monkeypatch.undo()

    assert await _user(db_session, "phone_e164", "+989123456789") is None
    row = await _pending(db_session, registration_id)
    assert row["status"] == "OTP_VERIFIED"
    # And the same cookie still finishes the registration afterwards.
    assert (await _set_password(api_client, cookie)).status_code == 201


async def test_nfr007_concurrent_password_creates_one_account(
    client_for, migrated_engine: AsyncEngine, test_database_url
):
    # Two requests with the same cookie at the same moment (double click):
    # the row lock lets one create the account; the other finds no row.
    phone = "+989188888888"
    token = new_opaque_token()
    async with migrated_engine.begin() as conn:
        await conn.execute(
            text(
                "INSERT INTO pending_registrations "
                "(name, contact_type, contact_value, status, continuation_token_hash, "
                "otp_verified_at) VALUES ('هم‌زمان', 'PHONE', :v, 'OTP_VERIFIED', :h, now())"
            ),
            {"v": phone, "h": token_hash(token)},
        )
    client = client_for(create_app(make_settings(database_url=test_database_url)))
    try:
        responses = await asyncio.gather(_set_password(client, token), _set_password(client, token))
        assert sorted(r.status_code for r in responses) == [201, 401]
        async with migrated_engine.connect() as conn:
            users = await conn.scalar(
                text("SELECT count(*) FROM users WHERE phone_e164 = :v"), {"v": phone}
            )
            pending = await conn.scalar(
                text("SELECT count(*) FROM pending_registrations WHERE contact_value = :v"),
                {"v": phone},
            )
        assert (users, pending) == (1, 0)
    finally:
        async with migrated_engine.begin() as conn:
            await conn.execute(text("DELETE FROM users WHERE phone_e164 = :v"), {"v": phone})
            await conn.execute(
                text("DELETE FROM pending_registrations WHERE contact_value = :v"), {"v": phone}
            )


async def test_fr003_service_rejects_missing_token(db_session):
    with pytest.raises(AppError) as info:
        await complete_registration(db_session, None, PASSWORD)
    assert info.value.code == "REGISTRATION_TOKEN_INVALID"
