"""Rate limits on the sensitive endpoints (P3-T10: NFR-011, design document 3.3).

Each test gets a new app, so the in-memory counters start at zero. Most tests
use the MVP defaults; one shows that the limits come from configuration.
"""

import httpx
import pytest

from app.core.ratelimit import RateLimitConfig, RateLimiter
from tests.test_auth_sessions import ORIGIN, _insert_user

pytestmark = pytest.mark.anyio

H = {"Origin": ORIGIN}


def _assert_limited(response: httpx.Response) -> None:
    assert response.status_code == 429, response.text
    assert response.json()["code"] == "RATE_LIMITED"
    assert int(response.headers["Retry-After"]) >= 1


async def _login(
    client: httpx.AsyncClient, contact: str = "09123456789", password: str = "wrong-pass-1"
) -> httpx.Response:
    return await client.post(
        "/api/auth/login", json={"contact": contact, "password": password}, headers=H
    )


async def test_nfr011_login_limits(api_client, db_session):
    await _insert_user(db_session)
    # IP + contact: 5 per 15 minutes; the 6th attempt is refused, even with
    # the right password.
    for _ in range(5):
        assert (await _login(api_client)).status_code == 401
    _assert_limited(await _login(api_client, password="barg-pass-1"))
    # Another contact from the same IP is still allowed (IP bucket: 20).
    assert (await _login(api_client, "09120000000")).status_code == 401


async def test_nfr011_login_ip_limit(api_client):
    # IP alone: 20 per 15 minutes, over different contacts. Malformed contacts
    # count against the IP too.
    for n in range(19):
        assert (await _login(api_client, f"0912000{n:04d}")).status_code == 401
    assert (await _login(api_client, "not-a-contact")).status_code == 422
    _assert_limited(await _login(api_client, "09129999999"))


async def test_nfr011_register_limits(api_client):
    # Contact: 5 per hour.
    for _ in range(5):
        response = await api_client.post(
            "/api/auth/register", json={"name": "سارا", "contact": "09123456789"}, headers=H
        )
        assert response.status_code in (200, 201)
    _assert_limited(
        await api_client.post(
            "/api/auth/register", json={"name": "سارا", "contact": "09123456789"}, headers=H
        )
    )
    # IP: 10 per hour over all contacts (5 used above).
    for n in range(5):
        response = await api_client.post(
            "/api/auth/register", json={"name": "سارا", "contact": f"0912000{n:04d}"}, headers=H
        )
        assert response.status_code == 201
    _assert_limited(
        await api_client.post(
            "/api/auth/register", json={"name": "سارا", "contact": "09129999999"}, headers=H
        )
    )


async def test_nfr011_registration_otp_limits(api_client):
    start = await api_client.post(
        "/api/auth/register", json={"name": "سارا", "contact": "09123456789"}, headers=H
    )
    url = f"/api/auth/register/{start.json()['registration_id']}/otp"
    # OTP, per contact: 5 per 15 minutes.
    for _ in range(5):
        assert (await api_client.post(url, json={"code": "12"}, headers=H)).status_code == 422
    _assert_limited(await api_client.post(url, json={"code": "123456"}, headers=H))


async def test_nfr011_recovery_limits(api_client, db_session):
    await _insert_user(db_session)
    body = {"contact": "09123456789"}
    # Recovery, per contact: 5 per 15 minutes.
    for _ in range(5):
        assert (
            await api_client.post("/api/auth/password-reset", json=body, headers=H)
        ).status_code == 200
    _assert_limited(await api_client.post("/api/auth/password-reset", json=body, headers=H))
    # The OTP step of recovery is limited too (OTP scope, 5 per contact).
    otp = {"contact": "09123456789", "code": "12"}
    for _ in range(5):
        assert (
            await api_client.post("/api/auth/password-reset/otp", json=otp, headers=H)
        ).status_code == 422
    _assert_limited(await api_client.post("/api/auth/password-reset/otp", json=otp, headers=H))


async def test_nfr011_limits_are_configurable(api_app, api_client, db_session):
    api_app.state.rate_limiter = RateLimiter(
        RateLimitConfig.from_env({"RATE_LIMIT_LOGIN_IP": "2/1m"}), ""
    )
    await _insert_user(db_session)
    assert (await _login(api_client)).status_code == 401
    assert (await _login(api_client, "09120000000")).status_code == 401
    limited = await _login(api_client, "09121111111")
    _assert_limited(limited)
    assert int(limited.headers["Retry-After"]) <= 60
