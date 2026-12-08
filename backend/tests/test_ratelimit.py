"""P1-T07: in-memory rate limiter (NFR-011, ADR-007, design document 3.3)."""

import hashlib
import hmac

import pytest
from fastapi import APIRouter, Depends, FastAPI, Request
from httpx import ASGITransport, AsyncClient

from app.core.errors import AppError, install_error_handlers
from app.core.ratelimit import (
    SWEEP_INTERVAL_SECONDS,
    Rate,
    RateLimitConfig,
    RateLimitConfigError,
    RateLimiter,
    client_ip,
    get_rate_limiter,
    hash_contact,
    parse_rate,
)
from app.main import create_app
from app.settings import Settings, SettingsError

from .helpers import UNREACHABLE_DATABASE_URL

SECRET = "x" * 32


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def make_limiter(env: dict[str, str] | None = None) -> tuple[RateLimiter, FakeClock]:
    clock = FakeClock()
    return RateLimiter(RateLimitConfig.from_env(env or {}), SECRET, clock=clock), clock


def base_env(**extra: str) -> dict[str, str]:
    env = {
        "APP_ENV": "development",
        "DATABASE_URL": UNREACHABLE_DATABASE_URL,
        "APP_ORIGIN": "https://localhost",
    }
    env.update(extra)
    return env


# --- threshold ---------------------------------------------------------------


def test_ratelimit_threshold() -> None:
    limiter, _ = make_limiter({"RATE_LIMIT_OTP_IP": "3/1m"})
    for _ in range(3):
        limiter.hit("otp", ip="10.0.0.1")
    with pytest.raises(AppError) as exc:
        limiter.hit("otp", ip="10.0.0.1")
    assert exc.value.status_code == 429
    assert exc.value.code == "RATE_LIMITED"
    assert exc.value.headers == {"Retry-After": "60"}
    assert exc.value.detail == {"retry_after": 60}


@pytest.mark.anyio
async def test_ratelimit_threshold_http_response() -> None:
    """The 429 reaches the client in {code, detail} form with Retry-After."""
    limiter, _ = make_limiter({"RATE_LIMIT_LOGIN_IP": "2/15m"})
    app = FastAPI()
    install_error_handlers(app)
    app.state.rate_limiter = limiter
    router = APIRouter()

    @router.get("/limited")
    async def limited(
        request: Request, rl: RateLimiter = Depends(get_rate_limiter)
    ) -> dict[str, str]:
        rl.hit("login", ip=client_ip(request))
        return {"status": "ok"}

    app.include_router(router)

    transport = ASGITransport(app=app, client=("203.0.113.7", 1234))
    results = []
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        for _ in range(3):
            r = await client.get("/limited")
            results.append((r.status_code, r.json(), r.headers.get("retry-after")))
    assert [r[0] for r in results] == [200, 200, 429]
    assert results[2][1] == {"code": "RATE_LIMITED", "detail": {"retry_after": 900}}
    assert results[2][2] == "900"


def test_ratelimit_retry_after_counts_down() -> None:
    limiter, clock = make_limiter({"RATE_LIMIT_OTP_IP": "1/1m"})
    limiter.hit("otp", ip="10.0.0.1")
    clock.now += 45.2
    with pytest.raises(AppError) as exc:
        limiter.hit("otp", ip="10.0.0.1")
    assert exc.value.headers == {"Retry-After": "15"}


def test_ratelimit_window_resets() -> None:
    limiter, clock = make_limiter({"RATE_LIMIT_OTP_IP": "2/1m"})
    limiter.hit("otp", ip="10.0.0.1")
    limiter.hit("otp", ip="10.0.0.1")
    with pytest.raises(AppError):
        limiter.hit("otp", ip="10.0.0.1")
    clock.now += 60
    limiter.hit("otp", ip="10.0.0.1")


def test_ratelimit_sliding_window() -> None:
    """Old attempts leave the window one by one, not all at once."""
    limiter, clock = make_limiter({"RATE_LIMIT_OTP_IP": "2/1m"})
    limiter.hit("otp", ip="10.0.0.1")
    clock.now += 30
    limiter.hit("otp", ip="10.0.0.1")
    clock.now += 30  # the first attempt has left the window
    limiter.hit("otp", ip="10.0.0.1")
    with pytest.raises(AppError) as exc:
        limiter.hit("otp", ip="10.0.0.1")
    assert exc.value.headers == {"Retry-After": "30"}


def test_ratelimit_rejected_attempt_not_counted() -> None:
    limiter, clock = make_limiter({"RATE_LIMIT_OTP_IP": "1/1m"})
    limiter.hit("otp", ip="10.0.0.1")
    for _ in range(10):
        clock.now += 1
        with pytest.raises(AppError):
            limiter.hit("otp", ip="10.0.0.1")
    clock.now = 1000.0 + 60
    limiter.hit("otp", ip="10.0.0.1")


def test_ratelimit_keys_independent() -> None:
    limiter, _ = make_limiter({"RATE_LIMIT_OTP_IP": "1/1m", "RATE_LIMIT_RECOVERY_IP": "1/1m"})
    limiter.hit("otp", ip="10.0.0.1")
    limiter.hit("otp", ip="10.0.0.2")  # other IP
    limiter.hit("recovery", ip="10.0.0.1")  # other scope
    with pytest.raises(AppError):
        limiter.hit("otp", ip="10.0.0.1")


def test_ratelimit_login_ip_contact_bucket() -> None:
    """The IP + contact bucket is the strict one (5/15m by default)."""
    limiter, _ = make_limiter()
    for _ in range(5):
        limiter.hit("login", ip="10.0.0.1", contact="a@example.com")
    with pytest.raises(AppError):
        limiter.hit("login", ip="10.0.0.1", contact="a@example.com")
    # Same IP, another contact; same contact, another IP: both still allowed.
    limiter.hit("login", ip="10.0.0.1", contact="b@example.com")
    limiter.hit("login", ip="10.0.0.2", contact="a@example.com")


def test_ratelimit_login_contact_bucket_higher() -> None:
    """The contact-only bucket (20/15m) is higher, so attempts from other IPs
    cannot lock out the owner after only a few tries (design document 3.3)."""
    limiter, _ = make_limiter()
    for i in range(20):
        limiter.hit("login", ip=f"10.0.1.{i}", contact="a@example.com")
    with pytest.raises(AppError):
        limiter.hit("login", ip="10.0.2.1", contact="a@example.com")


def test_ratelimit_contact_stored_as_hmac() -> None:
    limiter, _ = make_limiter()
    limiter.hit("register", ip="10.0.0.1", contact="09121234567")
    expected = hmac.new(SECRET.encode(), b"09121234567", hashlib.sha256).hexdigest()
    assert hash_contact(SECRET, "09121234567") == expected
    keys = list(limiter._hits)
    assert ("register", "contact", expected) in keys
    assert all("09121234567" not in part for key in keys for part in key)


def test_ratelimit_unknown_scope() -> None:
    limiter, _ = make_limiter()
    with pytest.raises(ValueError):
        limiter.hit("notes", ip="10.0.0.1")


def test_ratelimit_memory_cleanup() -> None:
    limiter, clock = make_limiter({"RATE_LIMIT_OTP_IP": "5/1m"})
    for i in range(100):
        limiter.hit("otp", ip=f"10.0.0.{i}")
    assert limiter.bucket_count == 100
    clock.now += max(60, SWEEP_INTERVAL_SECONDS) + 1
    limiter.hit("otp", ip="10.9.9.9")
    assert limiter.bucket_count == 1


# --- configuration -----------------------------------------------------------


def test_ratelimit_config() -> None:
    """Every RATE_LIMIT_* value can be set in .env; unset ones use 3.3 defaults."""
    config = RateLimitConfig.from_env({"RATE_LIMIT_LOGIN_IP": "7/30s"})
    assert config.rates[("login", "ip")] == Rate(7, 30)
    assert config.rates[("login", "ip_contact")] == Rate(5, 900)
    assert config.rates[("login", "contact")] == Rate(20, 900)
    assert config.rates[("register", "ip")] == Rate(10, 3600)
    assert config.rates[("register", "contact")] == Rate(5, 3600)
    assert config.rates[("otp", "ip")] == Rate(15, 900)
    assert config.rates[("otp", "contact")] == Rate(5, 900)
    assert config.rates[("recovery", "ip")] == Rate(10, 900)
    assert config.rates[("recovery", "contact")] == Rate(5, 900)
    assert len(config.rates) == 9


def test_ratelimit_config_from_settings() -> None:
    settings = Settings.from_env(base_env(RATE_LIMIT_RECOVERY_CONTACT="2/2h"))
    assert settings.rate_limits.rates[("recovery", "contact")] == Rate(2, 7200)
    app = create_app(settings)
    limiter = app.state.rate_limiter
    limiter.hit("recovery", contact="a@example.com")
    limiter.hit("recovery", contact="a@example.com")
    with pytest.raises(AppError) as exc:
        limiter.hit("recovery", contact="a@example.com")
    assert exc.value.headers == {"Retry-After": "7200"}


@pytest.mark.parametrize("value", ["abc", "5", "5/", "/15m", "5/15d", "0/15m", "5/0m", "-1/1m"])
def test_ratelimit_config_invalid(value: str) -> None:
    with pytest.raises(RateLimitConfigError, match="RATE_LIMIT_OTP_IP"):
        parse_rate("RATE_LIMIT_OTP_IP", value)
    with pytest.raises(SettingsError, match="RATE_LIMIT_OTP_IP"):
        Settings.from_env(base_env(RATE_LIMIT_OTP_IP=value))


def test_ratelimit_config_units() -> None:
    assert parse_rate("X", "3/10s") == Rate(3, 10)
    assert parse_rate("X", " 3 / 2m ") == Rate(3, 120)
    assert parse_rate("X", "3/1h") == Rate(3, 3600)
