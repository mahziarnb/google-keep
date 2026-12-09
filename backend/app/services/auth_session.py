"""Login, session creation and refresh-token rotation (design document 3.1).

P3-T05 (FR-004, BR-007): a login creates one independent session (one per
device) with a fixed 30-day absolute lifetime, its first refresh token
(7 days, never past the session's end) and a 15-minute access token that
names the session.

P3-T07 (FR-005, NFR-004, NFR-007, UC-004): a refresh rotates the refresh
token atomically; a used or revoked token sent again revokes the whole
session (reuse detection).
"""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, literal, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.domain.validation import normalize_contact, validate_password
from app.models import SessionRefreshToken, User, UserSession
from app.security.passwords import hash_password, hash_password_async, verify_password_async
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


# --- P3-T07: refresh-token rotation (FR-005) -----------------------------


@dataclass(frozen=True)
class RefreshResult:
    access_token: str
    refresh_token: str
    refresh_expires_at: datetime


def _login_required() -> AppError:
    return AppError(401, "LOGIN_REQUIRED")


async def refresh_session(
    session: AsyncSession, jwt_secret: str, token: str | None
) -> RefreshResult:
    """Design document 3.1, steps 1 to 3, in this order."""
    if not token:
        raise _login_required()
    hashed = token_hash(token)

    # Step 1: only find which session the token belongs to; no decision yet.
    async with transaction(session):
        session_id = await session.scalar(
            select(SessionRefreshToken.session_id).where(SessionRefreshToken.token_hash == hashed)
        )
    if session_id is None:
        raise _login_required()

    new_token = new_opaque_token()
    failure: AppError | None = None
    async with transaction(session):
        # Transaction time: the same value for every timestamp written below.
        now = await session.scalar(select(func.now()))
        assert now is not None

        # Step 2: lock the session row. Concurrent refreshes of one session
        # wait here and then run one after the other (NFR-004).
        row = (
            await session.execute(
                select(UserSession, User.status)
                .join(User, User.id == UserSession.user_id)
                .where(UserSession.session_id == session_id)
                .with_for_update(of=UserSession)
                .execution_options(populate_existing=True)
            )
        ).one_or_none()
        if row is None:
            raise _login_required()
        user_session, user_status = row
        if (
            user_session.revoked_at is not None
            # After 30 days no refresh is allowed; the user logs in again.
            or user_session.absolute_expires_at <= now
            or user_status != "ACTIVE"
        ):
            raise _login_required()

        # Step 3: re-read the token after the lock, so a concurrent request's
        # change is seen.
        current = await session.scalar(
            select(SessionRefreshToken)
            .where(SessionRefreshToken.token_hash == hashed)
            .with_for_update()
            # Locked rows are always read fresh, never from the session cache.
            .execution_options(populate_existing=True)
        )
        assert current is not None  # tokens are only deleted with their session

        if current.rotated_at is not None or current.revoked_at is not None:
            # 3.1 Reuse (UC-004), with no grace window: revoke the session and
            # all its active tokens. This is committed before the 401.
            await _revoke_session(session, user_session, now)
            failure = _login_required()
        elif current.expires_at <= now:
            # 3.2 Unused but expired: no new token and the session stays.
            failure = AppError(401, "REFRESH_EXPIRED")
        else:
            # 3.3 Valid: retire the old token, then insert the new one. The
            # partial unique index allows only one active token per session,
            # so the old one must be marked first.
            current.rotated_at = now
            await session.flush()
            new_row = SessionRefreshToken(
                session_id=user_session.session_id,
                token_hash=token_hash(new_token),
                # Sliding 7 days, never past the session's absolute end.
                expires_at=min(now + REFRESH_TOKEN_TTL, user_session.absolute_expires_at),
            )
            session.add(new_row)
            user_session.last_used_at = now
            await session.flush()

    if failure is not None:
        raise failure
    access_token = create_access_token(jwt_secret, user_session.user_id, user_session.session_id)
    return RefreshResult(access_token, new_token, new_row.expires_at)


async def _revoke_session(session: AsyncSession, user_session: UserSession, now: datetime) -> None:
    user_session.revoked_at = now
    await session.execute(
        update(SessionRefreshToken)
        .where(
            SessionRefreshToken.session_id == user_session.session_id,
            SessionRefreshToken.rotated_at.is_(None),
            SessionRefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    await session.flush()


# --- P3-T08: logout and password change (FR-006, FR-007) -----------------


async def revoke_sessions(
    session: AsyncSession, session_ids: list[uuid.UUID], now: datetime
) -> None:
    """Revoke these sessions and every active refresh token of theirs."""
    if not session_ids:
        return
    await session.execute(
        update(UserSession)
        .where(UserSession.session_id.in_(session_ids), UserSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    await session.execute(
        update(SessionRefreshToken)
        .where(
            SessionRefreshToken.session_id.in_(session_ids),
            SessionRefreshToken.rotated_at.is_(None),
            SessionRefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


async def logout(session: AsyncSession, session_id: uuid.UUID) -> None:
    """FR-006: revoke only the current session; other devices stay logged in.

    The revocation is committed before the API answers and clears the cookies.
    """
    async with transaction(session):
        now = await session.scalar(select(func.now()))
        assert now is not None
        await session.scalar(
            select(UserSession.session_id)
            .where(UserSession.session_id == session_id)
            .with_for_update()
        )
        await revoke_sessions(session, [session_id], now)


async def change_password(
    session: AsyncSession,
    jwt_secret: str,
    user: User,
    session_id: uuid.UUID,
    current_password: str,
    raw_new_password: str,
) -> RefreshResult:
    """FR-007: check the current password, store the new hash, revoke every
    other session and issue fresh tokens for the current one (design
    document 3.1). Returns the current session's new tokens."""
    verified_hash = user.password_hash
    if not await verify_password_async(verified_hash, current_password):
        raise AppError(422, "WRONG_PASSWORD", {"field": "current_password"})
    new_password = validate_password(raw_new_password)
    # Slow on purpose; in a thread and outside any transaction (NFR-001).
    new_hash = await hash_password_async(new_password)

    new_token = new_opaque_token()
    async with transaction(session):
        now = await session.scalar(select(func.now()))
        assert now is not None
        # Lock order (design document 4.1): users, then its sessions.
        locked_hash = await session.scalar(
            select(User.password_hash)
            .where(User.id == user.id, User.status == "ACTIVE")
            .with_for_update(key_share=True)
        )
        if locked_hash is None:
            raise AppError(401, "UNAUTHORIZED")
        if locked_hash != verified_hash:
            # Changed by a concurrent request since the check above; the
            # current password the user typed may no longer be right.
            raise AppError(422, "WRONG_PASSWORD", {"field": "current_password"})

        sessions = list(
            await session.scalars(
                select(UserSession)
                .where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
                .order_by(UserSession.session_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        )
        current = next((s for s in sessions if s.session_id == session_id), None)
        if current is None or current.absolute_expires_at <= now:
            # Logged out or expired meanwhile.
            raise AppError(401, "UNAUTHORIZED")

        await session.execute(
            update(User).where(User.id == user.id).values(password_hash=new_hash, updated_at=now)
        )
        others = [s.session_id for s in sessions if s.session_id != session_id]
        await revoke_sessions(session, others, now)

        # The current session keeps going with a freshly rotated refresh token.
        await session.execute(
            update(SessionRefreshToken)
            .where(
                SessionRefreshToken.session_id == session_id,
                SessionRefreshToken.rotated_at.is_(None),
                SessionRefreshToken.revoked_at.is_(None),
            )
            .values(rotated_at=now)
        )
        expires_at = min(now + REFRESH_TOKEN_TTL, current.absolute_expires_at)
        session.add(
            SessionRefreshToken(
                session_id=session_id, token_hash=token_hash(new_token), expires_at=expires_at
            )
        )
        current.last_used_at = now
        await session.flush()

    access_token = create_access_token(jwt_secret, user.id, session_id)
    return RefreshResult(access_token, new_token, expires_at)
