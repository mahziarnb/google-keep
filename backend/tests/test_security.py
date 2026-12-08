"""Password hashing, access tokens and auth cookies (P3-T02: NFR-001, NFR-002, BR-007)."""

import logging
import uuid
from datetime import UTC, datetime, timedelta
from http.cookies import SimpleCookie

import jwt
import pytest
from starlette.responses import Response

from app.security.cookies import (
    ACCESS_COOKIE,
    REFRESH_COOKIE,
    REGISTRATION_COOKIE,
    RESET_COOKIE,
    clear_auth_cookies,
    set_auth_cookies,
    set_expiring_cookie,
)
from app.security.passwords import (
    hash_password,
    hash_password_async,
    needs_rehash,
    verify_password,
    verify_password_async,
)
from app.security.tokens import (
    ACCESS_TOKEN_TTL,
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    new_opaque_token,
    token_hash,
)

SECRET = "test-jwt-secret-of-at-least-32-bytes!!"
PASSWORD = "Barg-Secret-رمز-2026"


# --- NFR-001: Argon2id ---------------------------------------------------


def test_nfr001_argon2id(caplog):
    caplog.set_level(logging.DEBUG)
    first = hash_password(PASSWORD)
    second = hash_password(PASSWORD)

    assert first.startswith("$argon2id$v=19$m=65536,t=3,p=4$")
    # A fresh random salt every time: the same password gives different hashes.
    assert first != second
    assert PASSWORD not in first
    assert verify_password(first, PASSWORD)
    assert verify_password(second, PASSWORD)
    assert not verify_password(first, PASSWORD.lower())  # case-sensitive (BR-002)
    assert not verify_password(first, PASSWORD + " ")
    assert not needs_rehash(first)
    # Nothing about the password reaches the logs.
    assert PASSWORD not in caplog.text


def test_nfr001_broken_hash_is_a_failed_check():
    assert not verify_password("not-a-hash", PASSWORD)
    assert not verify_password("", PASSWORD)


@pytest.mark.anyio
async def test_nfr001_hashing_runs_in_a_thread():
    password_hash = await hash_password_async(PASSWORD)
    assert await verify_password_async(password_hash, PASSWORD)
    assert not await verify_password_async(password_hash, "wrong-password")


# --- Access token (BR-007) ----------------------------------------------


def test_jwt_contains_session_id():
    user_id, session_id = uuid.uuid4(), uuid.uuid4()
    now = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
    token = create_access_token(SECRET, user_id, session_id, now=now)

    claims = decode_access_token(SECRET, token, now=now + timedelta(minutes=1))
    assert claims.user_id == user_id
    assert claims.session_id == session_id
    assert claims.expires_at == now + ACCESS_TOKEN_TTL

    header = jwt.get_unverified_header(token)
    payload = jwt.decode(token, options={"verify_signature": False})
    assert header["alg"] == "HS256"
    assert payload["sid"] == str(session_id)
    assert payload["sub"] == str(user_id)
    assert payload["exp"] - payload["iat"] == 15 * 60


def test_jwt_expires_after_15_minutes():
    now = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
    token = create_access_token(SECRET, uuid.uuid4(), uuid.uuid4(), now=now)
    decode_access_token(SECRET, token, now=now + timedelta(minutes=14, seconds=59))
    with pytest.raises(InvalidTokenError):
        decode_access_token(SECRET, token, now=now + timedelta(minutes=15))


def test_jwt_rejects_wrong_secret_tampering_and_other_algorithms():
    now = datetime.now(UTC)
    token = create_access_token(SECRET, uuid.uuid4(), uuid.uuid4(), now=now)
    with pytest.raises(InvalidTokenError):
        decode_access_token("another-secret-of-at-least-32-bytes!!", token)

    header, payload, signature = token.split(".")
    flipped = signature[:-2] + ("AA" if signature[-2:] != "AA" else "BB")
    with pytest.raises(InvalidTokenError):
        decode_access_token(SECRET, f"{header}.{payload}.{flipped}")

    # An unsigned token ("alg": "none") is never accepted.
    claims = jwt.decode(token, options={"verify_signature": False})
    unsigned = jwt.encode(claims, None, algorithm="none")
    with pytest.raises(InvalidTokenError):
        decode_access_token(SECRET, unsigned)

    for garbage in ("", "abc", "a.b.c"):
        with pytest.raises(InvalidTokenError):
            decode_access_token(SECRET, garbage)


def test_jwt_rejects_other_token_types():
    now = datetime.now(UTC)
    token = create_access_token(SECRET, uuid.uuid4(), uuid.uuid4(), now=now)
    claims = jwt.decode(token, options={"verify_signature": False})
    claims["typ"] = "refresh"
    # Re-signed with the real key, but it is not an access token.
    from app.security.tokens import _signing_key

    forged = jwt.encode(claims, _signing_key(SECRET), algorithm="HS256")
    with pytest.raises(InvalidTokenError):
        decode_access_token(SECRET, forged)


def test_opaque_tokens_are_random_and_stored_as_sha256():
    tokens = {new_opaque_token() for _ in range(100)}
    assert len(tokens) == 100
    token = tokens.pop()
    assert len(token) >= 43
    digest = token_hash(token)
    assert len(digest) == 64  # fits CHAR(64) in the database
    assert digest == token_hash(token)
    assert token not in digest


# --- NFR-002: cookies ---------------------------------------------------


def _cookies(response: Response) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    for name, value in response.raw_headers:
        if name.decode() != "set-cookie":
            continue
        header = value.decode()
        jar: SimpleCookie = SimpleCookie()
        jar.load(header)
        for key, morsel in jar.items():
            attrs = {k: str(v) for k, v in morsel.items() if v}
            attrs["value"] = morsel.value
            attrs["raw"] = header
            result[key] = attrs
    return result


def _assert_secure_flags(cookie: dict[str, str]) -> None:
    raw = cookie["raw"].lower()
    assert "httponly" in raw
    assert "; secure" in raw
    assert "samesite=strict" in raw


def test_nfr002_cookie_flags():
    now = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
    response = Response()
    set_auth_cookies(response, "access.jwt", "refresh-opaque", now + timedelta(days=7), now=now)
    set_expiring_cookie(
        response, REGISTRATION_COOKIE, "reg-opaque", now + timedelta(hours=24), now=now
    )
    set_expiring_cookie(response, RESET_COOKIE, "reset.jwt", now + timedelta(minutes=10), now=now)
    cookies = _cookies(response)

    expected = {
        ACCESS_COOKIE.name: ("/api", 15 * 60),
        REFRESH_COOKIE.name: ("/api/auth", 7 * 24 * 3600),
        REGISTRATION_COOKIE.name: ("/api/auth/register", 24 * 3600),
        RESET_COOKIE.name: ("/api/auth/password-reset", 10 * 60),
    }
    assert set(cookies) == set(expected)
    for name, (path, max_age) in expected.items():
        cookie = cookies[name]
        _assert_secure_flags(cookie)
        assert cookie["path"] == path
        assert int(cookie["max-age"]) == max_age


def test_nfr002_clear_auth_cookies_keeps_flags_and_paths():
    response = Response()
    clear_auth_cookies(response)
    cookies = _cookies(response)
    assert set(cookies) == {ACCESS_COOKIE.name, REFRESH_COOKIE.name}
    for spec in (ACCESS_COOKIE, REFRESH_COOKIE):
        cookie = cookies[spec.name]
        _assert_secure_flags(cookie)
        assert cookie["path"] == spec.path
        assert int(cookie["max-age"]) == 0
        assert cookie["value"] == ""
