"""Profile: name and contacts (P4-T01 to P4-T03).

FR-009 to FR-013, BR-001, BR-003, BR-004, BR-008, BR-009, UC-002.
"""

import asyncio
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.main import create_app
from app.security.cookies import ACCESS_COOKIE
from tests.helpers import make_settings
from tests.test_auth_sessions import ORIGIN, PASSWORD, PASSWORD_HASH, _insert_user, _login

pytestmark = pytest.mark.anyio

PHONE = "+989123456789"


def _headers(access: str) -> dict[str, str]:
    return {"Origin": ORIGIN, "Cookie": f"{ACCESS_COOKIE.name}={access}"}


async def _signed_in(api_client: httpx.AsyncClient, db_session: AsyncSession) -> str:
    await _insert_user(db_session)
    access, _ = await _login(api_client)
    return access


async def _profile(client: httpx.AsyncClient, access: str) -> httpx.Response:
    return await client.get("/api/profile", headers={"Cookie": f"{ACCESS_COOKIE.name}={access}"})


async def _start(
    client: httpx.AsyncClient, access: str, kind: str, value: str, password: str = PASSWORD
) -> httpx.Response:
    return await client.post(
        f"/api/profile/contacts/{kind}",
        json={"current_password": password, "value": value},
        headers=_headers(access),
    )


async def _verify(
    client: httpx.AsyncClient, access: str, kind: str, code: str = "123456"
) -> httpx.Response:
    return await client.post(
        f"/api/profile/contacts/{kind}/verify", json={"code": code}, headers=_headers(access)
    )


async def _remove(
    client: httpx.AsyncClient, access: str, kind: str, password: str = PASSWORD
) -> httpx.Response:
    return await client.post(
        f"/api/profile/contacts/{kind}/remove",
        json={"current_password": password},
        headers=_headers(access),
    )


async def _requests(db_session: AsyncSession) -> list[dict[str, Any]]:
    rows = await db_session.execute(
        text(
            "SELECT contact_type, new_contact_value, created_at, expires_at "
            "FROM contact_change_requests ORDER BY contact_type"
        )
    )
    return [dict(r._mapping) for r in rows]


async def _user(db_session: AsyncSession, phone: str = PHONE) -> dict[str, Any]:
    row = await db_session.execute(
        text("SELECT id, name, email, phone_e164 FROM users WHERE phone_e164 = :p OR email = :p"),
        {"p": phone},
    )
    return dict(row.one()._mapping)


async def _login_with(client: httpx.AsyncClient, contact: str) -> int:
    response = await client.post(
        "/api/auth/login",
        json={"contact": contact, "password": PASSWORD},
        headers={"Origin": ORIGIN},
    )
    return response.status_code


# --- FR-009: view and rename ---------------------------------------------


async def test_fr009_profile_shows_name_and_contacts(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await _profile(api_client, access)
    assert response.status_code == 200
    assert response.json() == {
        "name": "سارا احمدی",
        "email": None,
        "phone": PHONE,
        "avatar_url": None,
        "pending_email": None,
        "pending_phone": None,
    }


async def test_fr009_profile_needs_a_session(api_client):
    assert (await api_client.get("/api/profile")).status_code == 401
    response = await api_client.patch(
        "/api/profile", json={"name": "علی"}, headers={"Origin": ORIGIN}
    )
    assert response.status_code == 401


async def test_fr009_rename_trims_and_saves(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await api_client.patch(
        "/api/profile", json={"name": "  علی رضایی  "}, headers=_headers(access)
    )
    assert response.status_code == 200
    assert response.json()["name"] == "علی رضایی"
    assert (await _user(db_session))["name"] == "علی رضایی"


@pytest.mark.parametrize("name", ["ع", "علی۲", "Ali3", "a" * 51, "علی@"])
async def test_br001_rename_rejects_invalid_names(api_client, db_session, name):
    access = await _signed_in(api_client, db_session)
    response = await api_client.patch("/api/profile", json={"name": name}, headers=_headers(access))
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_NAME"
    assert (await _user(db_session))["name"] == "سارا احمدی"


async def test_fr009_pending_request_shown_apart(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    await _start(api_client, access, "email", "Sara@Example.com ")
    body = (await _profile(api_client, access)).json()
    assert body["email"] is None
    assert body["pending_email"]["value"] == "sara@example.com"
    assert body["pending_phone"] is None


async def test_fr033_expired_request_is_not_shown(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    await _start(api_client, access, "email", "sara@example.com")
    await db_session.execute(
        text(
            "UPDATE contact_change_requests SET created_at = now() - interval '25 hours', "
            "expires_at = now() - interval '1 hour'"
        )
    )
    assert (await _profile(api_client, access)).json()["pending_email"] is None
    assert await _requests(db_session) == []
    response = await _verify(api_client, access, "email")
    assert response.status_code == 404
    assert response.json()["code"] == "CONTACT_REQUEST_NOT_FOUND"


# --- FR-010 / FR-011 / UC-002: add or change a contact --------------------


async def test_uc002_email_change_keeps_old_until_verified(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    await db_session.execute(
        text("UPDATE users SET email = 'old@example.com' WHERE phone_e164 = :p"), {"p": PHONE}
    )
    response = await _start(api_client, access, "email", "new@example.com")
    assert response.status_code == 201
    [request] = await _requests(db_session)
    assert request["new_contact_value"] == "new@example.com"
    assert (request["expires_at"] - request["created_at"]).total_seconds() == 24 * 3600

    # Step 2: the old email still works; the new one is not usable yet.
    assert await _login_with(api_client, "old@example.com") == 200
    assert await _login_with(api_client, "new@example.com") == 401

    # Step 3: the code switches atomically and the request is gone.
    response = await _verify(api_client, access, "email", "۱۲۳۴۵۶")
    assert response.status_code == 200
    assert response.json()["email"] == "new@example.com"
    assert response.json()["pending_email"] is None
    assert await _requests(db_session) == []
    assert await _login_with(api_client, "new@example.com") == 200
    assert await _login_with(api_client, "old@example.com") == 401


async def test_fr011_add_phone_normalized_to_e164(api_client, db_session):
    await db_session.execute(
        text(
            "INSERT INTO users (name, email, password_hash) VALUES ('ایمیلی', 'e@example.com', :h)"
        ),
        {"h": PASSWORD_HASH},
    )
    access, _ = await _login(api_client, "e@example.com")
    response = await _start(api_client, access, "phone", "۰۹۱۲۰۰۰۱۱۲۲")
    assert response.status_code == 201
    assert response.json()["pending_phone"]["value"] == "+989120001122"
    response = await _verify(api_client, access, "phone")
    assert response.json()["phone"] == "+989120001122"
    assert await _login_with(api_client, "09120001122") == 200


async def test_fr010_wrong_password_creates_nothing(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await _start(api_client, access, "email", "x@example.com", password="wrong-pass-1")
    assert response.status_code == 422
    assert response.json() == {"code": "WRONG_PASSWORD", "detail": {"field": "current_password"}}
    assert await _requests(db_session) == []


@pytest.mark.parametrize(
    ("kind", "value", "code"),
    [("email", "not-an-email", "INVALID_EMAIL"), ("phone", "08123456789", "INVALID_PHONE")],
)
async def test_fr010_fr011_invalid_format(api_client, db_session, kind, value, code):
    access = await _signed_in(api_client, db_session)
    response = await _start(api_client, access, kind, value)
    assert response.status_code == 422
    assert response.json()["code"] == code


async def test_fr011_same_contact_rejected(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await _start(api_client, access, "phone", "09123456789")
    assert response.status_code == 422
    assert response.json()["code"] == "SAME_CONTACT"


async def test_fr010_contact_of_another_account_rejected(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    await db_session.execute(
        text(
            "INSERT INTO users (name, email, password_hash) VALUES ('دیگری', 'o@example.com', 'x')"
        )
    )
    response = await _start(api_client, access, "email", "o@example.com")
    assert response.status_code == 409
    assert response.json()["code"] == "CONTACT_TAKEN"
    assert await _requests(db_session) == []


async def test_br008_new_request_replaces_old_with_fresh_window(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    await _start(api_client, access, "email", "first@example.com")
    await db_session.execute(
        text(
            "UPDATE contact_change_requests SET created_at = now() - interval '5 hours', "
            "expires_at = now() + interval '19 hours'"
        )
    )
    await _start(api_client, access, "email", "second@example.com")
    [request] = await _requests(db_session)
    assert request["new_contact_value"] == "second@example.com"
    now = (await db_session.execute(text("SELECT now()"))).scalar_one()
    assert request["created_at"] == now
    # One request per type: an email and a phone request can coexist.
    await _start(api_client, access, "phone", "09121112233")
    assert [r["contact_type"] for r in await _requests(db_session)] == ["EMAIL", "PHONE"]


async def test_br008_no_reservation_and_atomic_recheck(api_client, db_session):
    # UC-002: the pending email is not locked for others. If another account
    # takes it first, the final step fails and the profile stays unchanged.
    access = await _signed_in(api_client, db_session)
    await _start(api_client, access, "email", "race@example.com")
    await db_session.execute(
        text(
            "INSERT INTO users (name, email, password_hash) "
            "VALUES ('سریع', 'race@example.com', 'x')"
        )
    )
    response = await _verify(api_client, access, "email")
    assert response.status_code == 409
    assert response.json()["code"] == "CONTACT_TAKEN"
    user = await _user(db_session)
    assert user["email"] is None and user["phone_e164"] == PHONE
    assert await _requests(db_session) == []


async def test_fr010_verify_checks_the_code(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    await _start(api_client, access, "email", "x@example.com")
    response = await _verify(api_client, access, "email", "12ab56")
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_OTP"
    assert len(await _requests(db_session)) == 1


async def test_fr010_verify_without_request(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await _verify(api_client, access, "phone")
    assert response.status_code == 404
    assert response.json()["code"] == "CONTACT_REQUEST_NOT_FOUND"


async def test_fr010_unknown_contact_kind_rejected(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await _start(api_client, access, "fax", "x")
    assert response.status_code == 422


async def test_fr010_concurrent_verifications_one_wins(
    client_for, migrated_engine: AsyncEngine, test_database_url
):
    # Two accounts confirm the same new email at the same moment: the UNIQUE
    # constraint lets exactly one win; the other gets 409 and keeps its profile.
    phones = ("+989177770001", "+989177770002")
    async with migrated_engine.begin() as conn:
        for p in phones:
            await conn.execute(
                text(
                    "INSERT INTO users (name, phone_e164, password_hash) VALUES ('هم‌زمان', :p, :h)"
                ),
                {"p": p, "h": PASSWORD_HASH},
            )
    client = client_for(create_app(make_settings(database_url=test_database_url)))
    try:
        tokens = [(await _login(client, "0" + p[3:]))[0] for p in phones]
        for access in tokens:
            assert (await _start(client, access, "email", "same@example.com")).status_code == 201
        responses = await asyncio.gather(*(_verify(client, a, "email") for a in tokens))
        assert sorted(r.status_code for r in responses) == [200, 409]
        async with migrated_engine.connect() as conn:
            owners = (
                await conn.execute(
                    text("SELECT count(*) FROM users WHERE email = 'same@example.com'")
                )
            ).scalar_one()
            assert owners == 1
    finally:
        async with migrated_engine.begin() as conn:
            await conn.execute(
                text("DELETE FROM users WHERE phone_e164 = ANY(:p)"), {"p": list(phones)}
            )


# --- FR-013: cancel a pending request ------------------------------------


async def test_fr013_cancel_removes_request_only(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    await _start(api_client, access, "email", "x@example.com")
    response = await api_client.delete(
        "/api/profile/contacts/email/request", headers=_headers(access)
    )
    assert response.status_code == 200
    assert response.json()["pending_email"] is None
    assert response.json()["phone"] == PHONE
    assert await _requests(db_session) == []
    again = await api_client.delete("/api/profile/contacts/email/request", headers=_headers(access))
    assert again.status_code == 404
    assert again.json()["code"] == "CONTACT_REQUEST_NOT_FOUND"


# --- FR-012 / BR-009: remove a contact -----------------------------------


async def _with_both(api_client, db_session) -> str:
    access = await _signed_in(api_client, db_session)
    await db_session.execute(
        text("UPDATE users SET email = 'both@example.com' WHERE phone_e164 = :p"), {"p": PHONE}
    )
    return access


async def test_fr012_remove_email_when_phone_stays(api_client, db_session):
    access = await _with_both(api_client, db_session)
    response = await _remove(api_client, access, "email")
    assert response.status_code == 200
    assert response.json()["email"] is None
    assert response.json()["phone"] == PHONE
    # The removed email is free and no longer logs in.
    assert await _login_with(api_client, "both@example.com") == 401


async def test_br009_last_contact_cannot_be_removed(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    # Even with a pending email request (BR-009).
    await _start(api_client, access, "email", "pending@example.com")
    response = await _remove(api_client, access, "phone")
    assert response.status_code == 409
    assert response.json()["code"] == "LAST_CONTACT"
    assert (await _user(db_session))["phone_e164"] == PHONE


async def test_fr012_remove_needs_the_password(api_client, db_session):
    access = await _with_both(api_client, db_session)
    response = await _remove(api_client, access, "email", password="wrong-pass-1")
    assert response.status_code == 422
    assert response.json()["code"] == "WRONG_PASSWORD"
    assert (await _user(db_session))["email"] == "both@example.com"


async def test_fr012_remove_missing_contact(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await _remove(api_client, access, "email")
    assert response.status_code == 404
    assert response.json()["code"] == "CONTACT_NOT_SET"


async def test_nfr007_concurrent_removals_keep_one_contact(
    client_for, migrated_engine: AsyncEngine, test_database_url
):
    # Removing the email and the phone at the same moment: the user row lock
    # makes the second removal see the first, so one wins and the other gets
    # LAST_CONTACT; the account never ends up without a contact (NFR-007, BR-009).
    phone = "+989177770003"
    async with migrated_engine.begin() as conn:
        await conn.execute(
            text(
                "INSERT INTO users (name, phone_e164, email, password_hash) "
                "VALUES ('هم‌زمان', :p, 'race@example.com', :h)"
            ),
            {"p": phone, "h": PASSWORD_HASH},
        )
    client = client_for(create_app(make_settings(database_url=test_database_url)))
    try:
        access, _ = await _login(client, "0" + phone[3:])
        responses = await asyncio.gather(
            _remove(client, access, "email"), _remove(client, access, "phone")
        )
        assert sorted(r.status_code for r in responses) == [200, 409]
        assert [r.json()["code"] for r in responses if r.status_code == 409] == ["LAST_CONTACT"]
        async with migrated_engine.connect() as conn:
            row = (
                await conn.execute(
                    text(
                        "SELECT email, phone_e164 FROM users WHERE name = 'هم‌زمان' "
                        "AND (email = 'race@example.com' OR phone_e164 = :p)"
                    ),
                    {"p": phone},
                )
            ).one()
            assert (row.email is None) != (row.phone_e164 is None)
    finally:
        async with migrated_engine.begin() as conn:
            await conn.execute(
                text("DELETE FROM users WHERE email = 'race@example.com' OR phone_e164 = :p"),
                {"p": phone},
            )
