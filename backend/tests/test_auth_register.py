"""Registration before OTP (P3-T03: FR-001, FR-002, BR-005, UC-001)."""

import asyncio
import uuid
from datetime import timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import create_app
from app.security.cookies import REGISTRATION_COOKIE
from app.security.tokens import new_opaque_token, token_hash
from tests.helpers import make_settings

pytestmark = pytest.mark.anyio

ORIGIN = "https://localhost"
HEADERS = {"Origin": ORIGIN}
URL = "/api/auth/register"


async def _start(
    client: httpx.AsyncClient,
    name: str = "سارا احمدی",
    contact: str = "09123456789",
    cookie: str | None = None,
) -> httpx.Response:
    headers = dict(HEADERS)
    if cookie:
        headers["Cookie"] = f"{REGISTRATION_COOKIE.name}={cookie}"
    return await client.post(URL, json={"name": name, "contact": contact}, headers=headers)


async def _row(db_session: AsyncSession, registration_id: object) -> Any:
    result = await db_session.execute(
        text(
            "SELECT name, contact_type, contact_value, status, created_at, expires_at, "
            "continuation_token_hash, otp_verified_at "
            "FROM pending_registrations WHERE id = :id"
        ),
        {"id": registration_id},
    )
    return result.mappings().one_or_none()


async def _count(db_session: AsyncSession, contact_value: str) -> int:
    result = await db_session.execute(
        text("SELECT count(*) FROM pending_registrations WHERE contact_value = :v"),
        {"v": contact_value},
    )
    return int(result.scalar_one())


async def _insert_user(
    db_session: AsyncSession, email: str | None = None, phone: str | None = None
) -> None:
    await db_session.execute(
        text(
            "INSERT INTO users (name, email, phone_e164, password_hash) "
            "VALUES ('کاربر فعال', :email, :phone, 'x')"
        ),
        {"email": email, "phone": phone},
    )


async def _insert_pending(
    db_session: AsyncSession, contact_value: str, *, hours_ago: int = 0, contact_type: str = "PHONE"
) -> uuid.UUID:
    """A pending registration created `hours_ago` hours ago (24 h lifetime)."""
    registration_id = uuid.uuid4()
    await db_session.execute(
        text(
            "INSERT INTO pending_registrations "
            "(id, name, contact_type, contact_value, created_at, expires_at) "
            "VALUES (:id, 'نام قبلی', :t, :v, now() - make_interval(hours => :h), "
            "now() - make_interval(hours => :h) + interval '24 hours')"
        ),
        {"id": registration_id, "t": contact_type, "v": contact_value, "h": hours_ago},
    )
    return registration_id


async def _verify(db_session: AsyncSession, registration_id: uuid.UUID) -> str:
    """Put a row in OTP_VERIFIED, as P3-T04 will; returns the continuation token."""
    token = new_opaque_token()
    await db_session.execute(
        text(
            "UPDATE pending_registrations SET status = 'OTP_VERIFIED', "
            "continuation_token_hash = :h, otp_verified_at = now() WHERE id = :id"
        ),
        {"h": token_hash(token), "id": registration_id},
    )
    return token


# --- FR-001 --------------------------------------------------------------


async def test_uc001_pending_registration(api_client, db_session):
    # UC-001 step 1: mobile in local form, stored normalized with a 24-hour deadline.
    response = await _start(api_client, contact="۰۹۱۲۳۴۵۶۷۸۹")
    assert response.status_code == 201
    body = response.json()
    assert body["contact_type"] == "PHONE"
    assert body["contact_value"] == "+989123456789"
    assert body["status"] == "PENDING_OTP"
    assert body["next"] == "otp"

    row = await _row(db_session, body["registration_id"])
    assert row["contact_value"] == "+989123456789"
    assert row["status"] == "PENDING_OTP"
    assert row["expires_at"] - row["created_at"] == timedelta(hours=24)
    # No token in the answer, no cookie before the OTP step.
    assert "set-cookie" not in response.headers


async def test_fr001_email_is_normalized(api_client):
    response = await _start(api_client, contact="  Sara.Ahmadi+Notes@Example.COM ")
    assert response.status_code == 201
    assert response.json()["contact_type"] == "EMAIL"
    assert response.json()["contact_value"] == "sara.ahmadi+notes@example.com"


async def test_fr001_name_is_trimmed(api_client):
    response = await _start(api_client, name="  سارا احمدی  ")
    assert response.json()["name"] == "سارا احمدی"


@pytest.mark.parametrize(
    ("name", "contact", "code"),
    [
        ("س", "09123456789", "INVALID_NAME"),
        ("Sara2", "09123456789", "INVALID_NAME"),
        ("سارا", "0912345", "INVALID_PHONE"),
        ("سارا", "sara@", "INVALID_EMAIL"),
    ],
)
async def test_fr001_invalid_input_422(api_client, db_session, name, contact, code):
    response = await _start(api_client, name=name, contact=contact)
    assert response.status_code == 422
    assert response.json()["code"] == code
    assert (
        await db_session.execute(text("SELECT count(*) FROM pending_registrations"))
    ).scalar_one() == 0


async def test_fr001_missing_field_422(api_client):
    response = await api_client.post(URL, json={"name": "سارا"}, headers=HEADERS)
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    ("contact", "user"),
    [
        ("09123456789", {"phone": "+989123456789"}),
        ("Sara@Example.com", {"email": "sara@example.com"}),
    ],
)
async def test_fr001_active_account_409(api_client, db_session, contact, user):
    # Sent to login or recovery instead; no pending row is created.
    await _insert_user(db_session, **user)
    response = await _start(api_client, contact=contact)
    assert response.status_code == 409
    assert response.json()["code"] == "ACCOUNT_EXISTS"
    assert (
        await db_session.execute(text("SELECT count(*) FROM pending_registrations"))
    ).scalar_one() == 0


async def test_fr001_existing_pending_otp_continues(api_client, db_session):
    first = (await _start(api_client, name="نام اول")).json()
    response = await _start(api_client, name="نام دوم")
    assert response.status_code == 200
    body = response.json()
    # Same record, previous name kept, back to the OTP page.
    assert body["registration_id"] == first["registration_id"]
    assert body["name"] == "نام اول"
    assert body["next"] == "otp"
    assert await _count(db_session, "+989123456789") == 1


async def test_fr001_existing_verified_with_cookie_goes_to_password(api_client, db_session):
    registration_id = await _insert_pending(db_session, "+989123456789", hours_ago=1)
    token = await _verify(db_session, registration_id)

    with_cookie = await _start(api_client, cookie=token)
    assert with_cookie.status_code == 200
    assert with_cookie.json()["registration_id"] == str(registration_id)
    assert with_cookie.json()["status"] == "OTP_VERIFIED"
    assert with_cookie.json()["next"] == "password"

    # No cookie, or a wrong one: back to the OTP page.
    assert (await _start(api_client)).json()["next"] == "otp"
    assert (await _start(api_client, cookie=new_opaque_token())).json()["next"] == "otp"


async def test_fr001_expired_pending_is_replaced(api_client, db_session):
    # After 24 hours the contact is free again (BR-005).
    old_id = await _insert_pending(db_session, "+989123456789", hours_ago=25)
    response = await _start(api_client, name="نام جدید")
    assert response.status_code == 201
    body = response.json()
    assert body["registration_id"] != str(old_id)
    assert body["name"] == "نام جدید"
    assert await _row(db_session, old_id) is None
    assert await _count(db_session, "+989123456789") == 1


async def test_fr001_requires_origin(api_client):
    response = await api_client.post(URL, json={"name": "سارا", "contact": "09123456789"})
    assert response.status_code == 403
    assert response.json()["code"] == "ORIGIN_MISMATCH"


# --- FR-002 --------------------------------------------------------------


async def _edit(client: httpx.AsyncClient, registration_id: object, **body: str) -> httpx.Response:
    return await client.patch(f"{URL}/{registration_id}", json=body, headers=HEADERS)


async def test_fr002_edit_name(api_client, db_session):
    created = (await _start(api_client)).json()
    response = await _edit(api_client, created["registration_id"], name="  سارا رضایی ")
    assert response.status_code == 200
    assert response.json()["name"] == "سارا رضایی"
    assert response.json()["next"] == "otp"
    row = await _row(db_session, created["registration_id"])
    assert row["name"] == "سارا رضایی"


async def test_fr002_edit_contact_releases_old_one(api_client, db_session):
    created = (await _start(api_client)).json()
    response = await _edit(api_client, created["registration_id"], contact="sara@example.com")
    assert response.status_code == 200
    body = response.json()
    assert (body["contact_type"], body["contact_value"]) == ("EMAIL", "sara@example.com")
    assert body["status"] == "PENDING_OTP"
    # The old mobile is free: someone else can register with it.
    assert (await _start(api_client, name="کاربر دیگر")).status_code == 201


async def test_fr002_no_edit_after_otp_verified(api_client, db_session):
    # Precondition of FR-002: PENDING_OTP only. A verified registration is
    # locked; only the password step (FR-003) remains.
    registration_id = await _insert_pending(db_session, "+989123456789", hours_ago=1)
    token = await _verify(db_session, registration_id)
    before = await _row(db_session, registration_id)
    for body in ({"contact": "09351234567"}, {"name": "نام دیگر"}):
        response = await api_client.patch(
            f"{URL}/{registration_id}",
            json=body,
            headers={**HEADERS, "Cookie": f"{REGISTRATION_COOKIE.name}={token}"},
        )
        assert response.status_code == 409
        assert response.json()["code"] == "REGISTRATION_ALREADY_VERIFIED"
    after = await _row(db_session, registration_id)
    assert after == before


async def test_fr002_same_contact_is_not_a_change(api_client, db_session):
    created = (await _start(api_client)).json()
    response = await _edit(api_client, created["registration_id"], contact="+989123456789")
    assert response.status_code == 200
    assert response.json()["contact_value"] == "+989123456789"


@pytest.mark.parametrize("taken_by", ["account", "pending"])
async def test_fr002_duplicate_contact_409(api_client, db_session, taken_by):
    created = (await _start(api_client)).json()
    if taken_by == "account":
        await _insert_user(db_session, email="taken@example.com")
    else:
        await _insert_pending(db_session, "taken@example.com", contact_type="EMAIL", hours_ago=2)
    response = await _edit(api_client, created["registration_id"], contact="Taken@Example.com")
    assert response.status_code == 409
    assert response.json()["code"] == "CONTACT_TAKEN"
    row = await _row(db_session, created["registration_id"])
    assert row["contact_value"] == "+989123456789"


async def test_fr002_contact_of_expired_pending_is_free(api_client, db_session):
    created = (await _start(api_client)).json()
    old_id = await _insert_pending(
        db_session, "old@example.com", contact_type="EMAIL", hours_ago=30
    )
    response = await _edit(api_client, created["registration_id"], contact="old@example.com")
    assert response.status_code == 200
    assert await _row(db_session, old_id) is None


async def test_fr002_invalid_values_422(api_client):
    created = (await _start(api_client)).json()
    response = await _edit(api_client, created["registration_id"], name="1")
    assert (response.status_code, response.json()["code"]) == (422, "INVALID_NAME")
    response = await _edit(api_client, created["registration_id"])
    assert (response.status_code, response.json()["code"]) == (422, "VALIDATION_ERROR")


async def test_fr002_unknown_or_expired_registration_404(api_client, db_session):
    response = await _edit(api_client, uuid.uuid4(), name="سارا")
    assert (response.status_code, response.json()["code"]) == (404, "REGISTRATION_NOT_FOUND")
    expired_id = await _insert_pending(db_session, "+989351234567", hours_ago=24)
    response = await _edit(api_client, expired_id, name="سارا")
    assert (response.status_code, response.json()["code"]) == (404, "REGISTRATION_NOT_FOUND")


async def test_br005_no_extension(api_client, db_session):
    # Editing the name or the contact never moves the 24-hour deadline.
    registration_id = await _insert_pending(db_session, "+989123456789", hours_ago=5)
    before = await _row(db_session, registration_id)
    assert (await _edit(api_client, registration_id, name="نام تازه")).status_code == 200
    assert (await _edit(api_client, registration_id, contact="new@example.com")).status_code == 200
    assert (await _start(api_client, name="نام دیگر", contact="new@example.com")).status_code == 200
    after = await _row(db_session, registration_id)
    assert after["expires_at"] == before["expires_at"]
    assert after["created_at"] == before["created_at"]


async def test_fr001_concurrent_starts_make_one_registration(
    client_for, migrated_engine, test_database_url
):
    # Real commits from two connections at the same moment: the unique
    # constraint stops the second INSERT and that request continues the
    # first one's row instead of failing.
    contact = "09199999999"
    client = client_for(create_app(make_settings(database_url=test_database_url)))
    try:
        responses = await asyncio.gather(
            *(_start(client, name=f"نام {n}", contact=contact) for n in ("الف", "ب", "پ"))
        )
        codes = sorted(r.status_code for r in responses)
        assert codes == [200, 200, 201]
        assert len({r.json()["registration_id"] for r in responses}) == 1
    finally:
        async with migrated_engine.begin() as conn:
            await conn.execute(
                text("DELETE FROM pending_registrations WHERE contact_value = '+989199999999'")
            )


async def test_fr001_insert_race_is_retried(api_client, db_session, monkeypatch):
    # Force the race: the first lookup misses a row that already exists, so
    # the INSERT hits uq_pending_reg_contact; the retry must find that row.
    from app.services import registration as service

    existing_id = await _insert_pending(db_session, "+989123456789", hours_ago=1)
    real_find = service._find_active_pending
    calls = 0

    async def find_missing_once(*args: Any, **kwargs: Any) -> Any:
        nonlocal calls
        calls += 1
        return None if calls == 1 else await real_find(*args, **kwargs)

    monkeypatch.setattr(service, "_find_active_pending", find_missing_once)
    response = await _start(api_client)
    assert calls == 2
    assert response.status_code == 200
    assert response.json()["registration_id"] == str(existing_id)
