"""Access tokens (JWT) and opaque tokens (BR-007, NFR-002, design document 3.1).

Access token: a 15-minute HS256 JWT that names the user and the session
(`sid`). It is only a pointer: every request still checks in the database
that the session is not revoked or expired (ADR-006, P3-T06).

Opaque tokens (refresh, registration continuation): random strings that the
browser keeps in a cookie; the database stores only their SHA-256 hex digest
(CHAR(64) columns), so a database leak does not reveal usable tokens.

Password reset token: a 10-minute HS256 JWT whose key is derived from the
user's current password hash and contact, so it needs no table (P3-T09).
"""

import hashlib
import hmac
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt

ACCESS_TOKEN_TTL = timedelta(minutes=15)
ALGORITHM = "HS256"
ACCESS_TOKEN_TYPE = "access"

# SERVER_JWT_SECRET is turned into a fixed 32-byte HMAC key for this one
# purpose (domain separation). Production already requires 32+ bytes.
_KEY_LABEL = b"barg/access-token/v1"


class InvalidTokenError(Exception):
    """The token is missing, malformed, badly signed, expired or of another kind."""


@dataclass(frozen=True)
class AccessClaims:
    user_id: uuid.UUID
    session_id: uuid.UUID
    expires_at: datetime


def _signing_key(secret: str) -> bytes:
    return hmac.new(secret.encode("utf-8"), _KEY_LABEL, hashlib.sha256).digest()


def create_access_token(
    secret: str, user_id: uuid.UUID, session_id: uuid.UUID, now: datetime | None = None
) -> str:
    issued = now or datetime.now(UTC)
    payload = {
        "typ": ACCESS_TOKEN_TYPE,
        "sub": str(user_id),
        "sid": str(session_id),
        "iat": int(issued.timestamp()),
        "exp": int((issued + ACCESS_TOKEN_TTL).timestamp()),
    }
    return jwt.encode(payload, _signing_key(secret), algorithm=ALGORITHM)


def decode_access_token(secret: str, token: str, now: datetime | None = None) -> AccessClaims:
    try:
        payload = jwt.decode(
            token,
            _signing_key(secret),
            # Only HS256: never "none" or an algorithm named by the token.
            algorithms=[ALGORITHM],
            options={
                "require": ["typ", "sub", "sid", "iat", "exp"],
                "verify_exp": False,
                "verify_iat": False,
            },
        )
        if payload["typ"] != ACCESS_TOKEN_TYPE:
            raise InvalidTokenError("wrong token type")
        expires_at = datetime.fromtimestamp(int(payload["exp"]), UTC)
        # Time is checked here instead of by PyJWT, so tests can pass their own clock.
        if expires_at <= (now or datetime.now(UTC)):
            raise InvalidTokenError("expired")
        return AccessClaims(
            user_id=uuid.UUID(payload["sub"]),
            session_id=uuid.UUID(payload["sid"]),
            expires_at=expires_at,
        )
    except (jwt.PyJWTError, KeyError, ValueError, TypeError) as exc:
        raise InvalidTokenError(str(exc)) from exc


def new_opaque_token() -> str:
    """A random URL-safe token with 256 bits of entropy."""
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    """SHA-256 hex digest (64 characters), the only form stored in the database."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# --- Password reset token (P3-T09: FR-008, design document 3.1) ----------

RESET_TOKEN_TTL = timedelta(minutes=10)
RESET_TOKEN_TYPE = "reset"
_RESET_KEY_LABEL = b"barg/password-reset/v1"


@dataclass(frozen=True)
class ResetClaims:
    user_id: uuid.UUID
    contact_value: str


def _reset_key(secret: str, user_id: uuid.UUID, password_hash: str, contact_value: str) -> bytes:
    """HMAC-SHA256(SERVER_RESET_SECRET, user_id || password_hash || contact_value).

    The key depends on the current password hash and contact, so a token
    stops working once the password or the contact changes: it can be used
    only once (design document 3.1).
    """
    message = b"\n".join(
        (_RESET_KEY_LABEL, str(user_id).encode(), password_hash.encode(), contact_value.encode())
    )
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).digest()


def create_reset_token(
    secret: str,
    user_id: uuid.UUID,
    password_hash: str,
    contact_value: str,
    now: datetime | None = None,
) -> str:
    issued = now or datetime.now(UTC)
    payload = {
        "typ": RESET_TOKEN_TYPE,
        "sub": str(user_id),
        # Needed to rebuild the key; the cookie is HttpOnly and only sent to
        # the reset path.
        "cv": contact_value,
        "iat": int(issued.timestamp()),
        "exp": int((issued + RESET_TOKEN_TTL).timestamp()),
    }
    key = _reset_key(secret, user_id, password_hash, contact_value)
    return jwt.encode(payload, key, algorithm=ALGORITHM)


def read_reset_claims(token: str) -> ResetClaims:
    """Who the token claims to be for, WITHOUT checking it.

    Only used to find the user whose hash rebuilds the key; nothing may be
    trusted before `verify_reset_token` succeeds.
    """
    try:
        payload = jwt.decode(token, options={"verify_signature": False})
        if payload.get("typ") != RESET_TOKEN_TYPE:
            raise InvalidTokenError("wrong token type")
        return ResetClaims(uuid.UUID(payload["sub"]), str(payload["cv"]))
    except (jwt.PyJWTError, KeyError, ValueError, TypeError) as exc:
        raise InvalidTokenError(str(exc)) from exc


def verify_reset_token(
    secret: str,
    token: str,
    user_id: uuid.UUID,
    password_hash: str,
    contact_value: str,
    now: datetime | None = None,
) -> None:
    """Raise InvalidTokenError unless the token is valid for this user now."""
    key = _reset_key(secret, user_id, password_hash, contact_value)
    try:
        payload = jwt.decode(
            token,
            key,
            algorithms=[ALGORITHM],
            options={
                "require": ["typ", "sub", "cv", "iat", "exp"],
                "verify_exp": False,
                "verify_iat": False,
            },
        )
    except jwt.PyJWTError as exc:
        raise InvalidTokenError(str(exc)) from exc
    if payload["typ"] != RESET_TOKEN_TYPE or payload["sub"] != str(user_id):
        raise InvalidTokenError("wrong token")
    if datetime.fromtimestamp(int(payload["exp"]), UTC) <= (now or datetime.now(UTC)):
        raise InvalidTokenError("expired")
