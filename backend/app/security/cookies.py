"""Auth cookies (NFR-002, ADR-003).

Every auth cookie is HttpOnly (JavaScript cannot read it), Secure (sent only
over HTTPS, which Development uses too) and SameSite=Strict (not sent on
requests started by other sites). Tokens are never put in localStorage or a
response body. Each cookie's Path is as narrow as its endpoints allow, so the
browser does not send it anywhere else.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from starlette.responses import Response

from app.security.tokens import ACCESS_TOKEN_TTL


@dataclass(frozen=True)
class CookieSpec:
    name: str
    path: str


# Every API request needs the access token.
ACCESS_COOKIE = CookieSpec("access_token", "/api")
# Only refresh and logout read the refresh token.
REFRESH_COOKIE = CookieSpec("refresh_token", "/api/auth")
# Registration continuation after the OTP step (FR-003, BR-005).
REGISTRATION_COOKIE = CookieSpec("registration_token", "/api/auth/register")
# Password reset after the OTP step (FR-008, design document 3.1).
RESET_COOKIE = CookieSpec("reset_token", "/api/auth/password-reset")

AUTH_COOKIES = (ACCESS_COOKIE, REFRESH_COOKIE)


def _seconds_until(expires_at: datetime, now: datetime | None) -> int:
    return max(0, int((expires_at - (now or datetime.now(UTC))).total_seconds()))


def set_token_cookie(response: Response, spec: CookieSpec, value: str, max_age: int) -> None:
    response.set_cookie(
        spec.name,
        value,
        max_age=max_age,
        path=spec.path,
        secure=True,
        httponly=True,
        samesite="strict",
    )


def clear_cookie(response: Response, spec: CookieSpec) -> None:
    # Same name, path and flags, so the browser replaces and then drops it.
    response.delete_cookie(spec.name, path=spec.path, secure=True, httponly=True, samesite="strict")


def set_auth_cookies(
    response: Response,
    access_token: str,
    refresh_token: str,
    refresh_expires_at: datetime,
    now: datetime | None = None,
) -> None:
    """Access token for 15 minutes; refresh token until its own expiry (BR-007)."""
    set_token_cookie(response, ACCESS_COOKIE, access_token, int(ACCESS_TOKEN_TTL.total_seconds()))
    set_token_cookie(
        response, REFRESH_COOKIE, refresh_token, _seconds_until(refresh_expires_at, now)
    )


def clear_auth_cookies(response: Response) -> None:
    for spec in AUTH_COOKIES:
        clear_cookie(response, spec)


def set_expiring_cookie(
    response: Response,
    spec: CookieSpec,
    value: str,
    expires_at: datetime,
    now: datetime | None = None,
) -> None:
    """For tokens that end at a fixed time (registration, password reset)."""
    set_token_cookie(response, spec, value, _seconds_until(expires_at, now))
