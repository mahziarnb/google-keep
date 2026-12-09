"""Logout and password change (P3-T08: FR-006, FR-007, BR-007)."""

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.security.cookies import ACCESS_COOKIE, REFRESH_COOKIE
from app.security.passwords import verify_password
from tests.test_auth_sessions import (
    ORIGIN,
    PASSWORD,
    _cleared,
    _insert_user,
    _login,
    _me,
    _refresh,
    _session_of,
    _token,
    _value,
)

pytestmark = pytest.mark.anyio

NEW_PASSWORD = "new-barg-pass-2"


async def _logout(client: httpx.AsyncClient, access: str | None) -> httpx.Response:
    headers = {"Origin": ORIGIN}
    if access is not None:
        headers["Cookie"] = f"{ACCESS_COOKIE.name}={access}"
    return await client.post("/api/auth/logout", headers=headers)


async def _change(
    client: httpx.AsyncClient, access: str, current: str = PASSWORD, new: str = NEW_PASSWORD
) -> httpx.Response:
    return await client.post(
        "/api/auth/password",
        json={"current_password": current, "new_password": new},
        headers={"Origin": ORIGIN, "Cookie": f"{ACCESS_COOKIE.name}={access}"},
    )


async def _password_hash(db_session: AsyncSession) -> str:
    result = await db_session.execute(
        text("SELECT password_hash FROM users WHERE phone_e164 = '+989123456789'")
    )
    return str(result.scalar_one())


# --- FR-006: logout ------------------------------------------------------


async def test_fr006_logout_revokes_current_session(api_client, db_session):
    await _insert_user(db_session)
    access, refresh = await _login(api_client)
    response = await _logout(api_client, access)
    assert response.status_code == 204
    # Cookies are removed after the revocation is stored.
    assert _cleared(response, ACCESS_COOKIE.name)
    assert _cleared(response, REFRESH_COOKIE.name)
    assert (await _session_of(db_session, refresh))["revoked_at"] is not None
    assert (await _token(db_session, refresh))["revoked_at"] is not None
    # Both tokens of this session are unusable at once.
    assert (await _me(api_client, access)).status_code == 401
    assert (await _refresh(api_client, refresh)).status_code == 401


async def test_fr006_other_sessions_stay(api_client, db_session):
    await _insert_user(db_session)
    access_a, _ = await _login(api_client)
    access_b, refresh_b = await _login(api_client)
    assert (await _logout(api_client, access_a)).status_code == 204
    assert (await _me(api_client, access_b)).status_code == 200
    assert (await _session_of(db_session, refresh_b))["revoked_at"] is None
    assert (await _refresh(api_client, refresh_b)).status_code == 204


async def test_fr006_logout_needs_a_session(api_client):
    assert (await _logout(api_client, None)).status_code == 401


async def test_fr006_logout_requires_origin(api_client, db_session):
    await _insert_user(db_session)
    access, _ = await _login(api_client)
    response = await api_client.post(
        "/api/auth/logout", headers={"Cookie": f"{ACCESS_COOKIE.name}={access}"}
    )
    assert response.status_code == 403
    assert (await _me(api_client, access)).status_code == 200


# --- FR-007: password change ---------------------------------------------


async def test_fr007_change_password(api_client, db_session):
    await _insert_user(db_session)
    access, refresh = await _login(api_client)
    other_access, other_refresh = await _login(api_client)

    response = await _change(api_client, access)
    assert response.status_code == 204, response.text
    assert verify_password(await _password_hash(db_session), NEW_PASSWORD)

    # Every other session is revoked at once.
    assert (await _me(api_client, other_access)).status_code == 401
    assert (await _session_of(db_session, other_refresh))["revoked_at"] is not None
    assert (await _refresh(api_client, other_refresh)).status_code == 401

    # The current session stays, with freshly issued tokens.
    new_access = _value(response, ACCESS_COOKIE.name)
    new_refresh = _value(response, REFRESH_COOKIE.name)
    assert (await _session_of(db_session, refresh))["revoked_at"] is None
    assert (await _token(db_session, refresh))["rotated_at"] is not None
    assert (await _me(api_client, new_access)).status_code == 200
    assert (await _refresh(api_client, new_refresh)).status_code == 204

    # Only the new password logs in now.
    old = await api_client.post(
        "/api/auth/login",
        json={"contact": "09123456789", "password": PASSWORD},
        headers={"Origin": ORIGIN},
    )
    assert old.status_code == 401
    new = await api_client.post(
        "/api/auth/login",
        json={"contact": "09123456789", "password": NEW_PASSWORD},
        headers={"Origin": ORIGIN},
    )
    assert new.status_code == 200


async def test_fr007_wrong_current_password(api_client, db_session):
    await _insert_user(db_session)
    access, _ = await _login(api_client)
    other_access, _ = await _login(api_client)
    before = await _password_hash(db_session)

    response = await _change(api_client, access, current="wrong-pass-9")
    assert response.status_code == 422
    assert response.json() == {"code": "WRONG_PASSWORD", "detail": {"field": "current_password"}}
    # Nothing changed: same hash, other sessions still logged in.
    assert await _password_hash(db_session) == before
    assert (await _me(api_client, other_access)).status_code == 200


@pytest.mark.parametrize("new", ["short1a", "12345678", "x" * 65])
async def test_fr007_new_password_policy(api_client, db_session, new):
    await _insert_user(db_session)
    access, _ = await _login(api_client)
    before = await _password_hash(db_session)
    response = await _change(api_client, access, new=new)
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_PASSWORD"
    assert await _password_hash(db_session) == before


async def test_fr007_needs_a_session(api_client, db_session):
    await _insert_user(db_session)
    access, _ = await _login(api_client)
    await _logout(api_client, access)
    assert (await _change(api_client, access)).status_code == 401
