"""Login and session creation (P3-T05: FR-004, BR-007, design document 3.1).

A login creates one independent session (one per device) with a fixed
30-day absolute lifetime, its first refresh token (7 days, never past the
session's end) and a 15-minute access token that names the session.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, literal, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.domain.validation import normalize_contact
from app.models import SessionRefreshToken, User, UserSession
from app.security.passwords import hash_password, verify_password_async
from app.security.tokens import create_access_token, new_opaque_token, token_hash

# BR-007
SESSION_ABSOLUTE_TTL = timedelta(days=30)
REFRESH_TOKEN_TTL = timedelta(days=7)

# Long user agents are cut; the column is only shown to help tell devices apart.
USER_AGENT_MAX = 512

# Compared against when the contact has no account, so a login for an unknown
# contact takes as long as one with a wrong password (no account discovery
# by timing). Made once, at import, with the same parameters as real hashes.
_DUMMY_HASH = hash_password("barg-dummy-password-for-timing")


@dataclass(frozen=True)
class LoginResult:
    user: User
    session: UserSession
    access_token: str
    refresh_token: str
    refresh_expires_at: datetime


def _invalid_credentials() -> AppError:
    # One answer for "no such account" and "wrong password" (FR-004).
    return AppError(401, "INVALID_CREDENTIALS")


async def login(
    session: AsyncSession,
    jwt_secret: str,
    raw_contact: str,
    password: str,
    user_agent: str | None,
) -> LoginResult:
    """FR-004: check contact and password, then create the session and tokens."""
    contact_type, contact_value = normalize_contact(raw_contact)
    column = User.email if contact_type == "EMAIL" else User.phone_e164

    async with transaction(session):
        user = await session.scalar(
            select(User).where(column == contact_value, User.status == "ACTIVE")
        )
    # Slow on purpose; in a thread and outside any transaction (NFR-001).
    matches = await verify_password_async(
        user.password_hash if user is not None else _DUMMY_HASH, password
    )
    if user is None or not matches:
        # No session row and no cookie for a failed login.
        raise _invalid_credentials()

    refresh_token = new_opaque_token()
    async with transaction(session):
        # Every contact on an account is verified: an account is only created
        # after OTP (FR-003) and contact changes also need OTP (FR-010/011).
        user_session = UserSession(
            user_id=user.id,
            user_agent=user_agent[:USER_AGENT_MAX] if user_agent else None,
            # Database time, like created_at: created_at + 30 days.
            absolute_expires_at=func.now() + literal(SESSION_ABSOLUTE_TTL),
        )
        session.add(user_session)
        await session.flush()
        await session.refresh(user_session)

        token_row = SessionRefreshToken(
            session_id=user_session.session_id,
            token_hash=token_hash(refresh_token),
            # min(now + 7 days, session end) (design document 3.1).
            expires_at=func.least(
                func.now() + literal(REFRESH_TOKEN_TTL), user_session.absolute_expires_at
            ),
        )
        session.add(token_row)
        await session.flush()
        await session.refresh(token_row)

    # FR-004 step 4 ("reset the remaining OTP limits") has nothing to do in
    # the MVP: OTP is a mock with no counters or lockout (BR-006). The real
    # OTP service would reset them here.

    access_token = create_access_token(jwt_secret, user.id, user_session.session_id)
    return LoginResult(user, user_session, access_token, refresh_token, token_row.expires_at)
