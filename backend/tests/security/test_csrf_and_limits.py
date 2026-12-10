"""CSRF on every state-changing route, and the OTP limits of the profile (P8-T02).

Design document 3.2: a POST, PUT, PATCH or DELETE whose Origin is not the
app's own is refused with 403 ORIGIN_MISMATCH before anything runs, even with
a valid session cookie (the cookies are also SameSite=Strict, NFR-002).
NFR-011: the OTP request and confirmation for a new email or mobile in the
profile count against the "otp" limit, like registration and recovery; and
every check of a signed-in user's current password counts against the
"login" limit of that user (A-45).
"""

import uuid

import pytest
from fastapi import FastAPI

from tests.test_auth_ratelimits import _assert_limited
from tests.test_auth_sessions import PASSWORD
from tests.test_notes import _headers, _signed_in

pytestmark = pytest.mark.anyio

STATE_CHANGING = {"post", "put", "patch", "delete"}


def _routes(app: FastAPI) -> list[tuple[str, str]]:
    routes = []
    for template, operations in app.openapi()["paths"].items():
        for method in operations:
            if method in STATE_CHANGING:
                path = template
                for name in ("note_id", "image_id", "version_id", "label_id", "registration_id"):
                    path = path.replace("{" + name + "}", str(uuid.uuid4()))
                routes.append((method.upper(), path.replace("{kind}", "email")))
    return routes


async def test_csrf_every_state_changing_route_refuses_foreign_origin(
    api_app, api_client, db_session
):
    access = await _signed_in(api_client, db_session)
    session_cookie = _headers(access)["Cookie"]
    routes = _routes(api_app)
    assert len(routes) > 30
    failures = []
    for method, path in routes:
        for origin in ("https://evil.example", None):
            headers = {"Cookie": session_cookie}
            if origin:
                headers["Origin"] = origin
            response = await api_client.request(method, path, headers=headers, json={})
            code = response.json().get("code")
            if (response.status_code, code) != (403, "ORIGIN_MISMATCH"):
                failures.append(f"{method} {path} origin={origin}: {response.status_code} {code}")
    assert failures == []


async def test_nfr011_profile_contact_otp_limits(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    headers = _headers(access)
    new_email = "new@example.com"
    start = {"current_password": PASSWORD, "value": new_email}
    # Request: 5 per 15 minutes for one new contact.
    for _ in range(5):
        response = await api_client.post("/api/profile/contacts/email", json=start, headers=headers)
        assert response.status_code == 201, response.text
    _assert_limited(
        await api_client.post("/api/profile/contacts/email", json=start, headers=headers)
    )


async def test_nfr011_profile_contact_verify_limits(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    headers = _headers(access)
    start = {"current_password": PASSWORD, "value": "other@example.com"}
    assert (
        await api_client.post("/api/profile/contacts/email", json=start, headers=headers)
    ).status_code == 201
    # Confirmation counts against the same new contact: 1 request + 4 tries = 5.
    url = "/api/profile/contacts/email/verify"
    for _ in range(4):
        response = await api_client.post(url, json={"code": "12"}, headers=headers)
        assert response.status_code == 422, response.text
    _assert_limited(await api_client.post(url, json={"code": "123456"}, headers=headers))


async def test_nfr011_current_password_checks_are_limited(api_client, db_session):
    # A stolen session must not allow faster password guessing than login:
    # change password, add/change a contact and remove one share one bucket
    # per user (5 per 15 minutes from one IP).
    access = await _signed_in(api_client, db_session)
    headers = _headers(access)
    wrong = "wrong-pass-9"
    attempts = [
        ("/api/auth/password", {"current_password": wrong, "new_password": "new-pass-12"}),
        ("/api/profile/contacts/email", {"current_password": wrong, "value": "a@example.com"}),
        ("/api/profile/contacts/phone/remove", {"current_password": wrong}),
        ("/api/auth/password", {"current_password": wrong, "new_password": "new-pass-12"}),
        ("/api/profile/contacts/email", {"current_password": wrong, "value": "b@example.com"}),
    ]
    for url, body in attempts:
        response = await api_client.post(url, json=body, headers=headers)
        assert response.status_code not in (200, 201, 204, 429), (url, response.text)
    # The sixth try is refused even with the right password.
    right = {"current_password": PASSWORD, "new_password": "new-pass-12"}
    _assert_limited(await api_client.post("/api/auth/password", json=right, headers=headers))
