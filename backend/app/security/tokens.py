"""Access tokens (JWT) and opaque tokens (BR-007, NFR-002, design document 3.1).

Access token: a 15-minute HS256 JWT that names the user and the session
(`sid`). It is only a pointer: every request still checks in the database
that the session is not revoked or expired (ADR-006, P3-T06).

Opaque tokens (refresh, registration continuation): random strings that the
browser keeps in a cookie; the database stores only their SHA-256 hex digest
(CHAR(64) columns), so a database leak does not reveal usable tokens.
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
