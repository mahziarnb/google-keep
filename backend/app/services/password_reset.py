"""Password recovery (P3-T09: FR-008, BR-006, BR-007, design document 3.1).

Stateless, with no table. The answers never show whether a contact has an
account (owner's decision A-27): an unknown contact gets the same status,
body and cookie shape as a real one, but never a usable reset token.

1. start: the contact is only normalized; nothing is looked up, stored or
   sent (mock OTP, BR-006);
2. mock OTP (any 6 digits): for an ACTIVE account (every contact on an
   account is verified, FR-003 and FR-010/011) a 10-minute reset token whose
   key is derived from the user's current password hash and contact; for an
   unknown contact a decoy of the same shape, signed with a random key that
   is thrown away, so it can never be accepted (FR-008: no permission to
   continue);
3. new password: the token is checked again under a row lock, the hash is
   replaced and every session of the user is revoked. Because the key
   depends on the old hash, the token cannot be used a second time.
"""

import secrets
import uuid
from dataclasses import dataclass

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.domain.validation import ContactType, normalize_contact, validate_password
from app.models import User, UserSession
from app.security.passwords import hash_password_async
from app.security.tokens import (
    InvalidTokenError,
    create_reset_token,
    read_reset_claims,
    verify_reset_token,
)
from app.services.auth_session import revoke_sessions
from app.services.registration import check_mock_otp


@dataclass(frozen=True)
class ResetContact:
    contact_type: ContactType
    contact_value: str


def _token_invalid() -> AppError:
    # The user starts the recovery again (new OTP).
    return AppError(401, "RESET_TOKEN_INVALID")


def start_reset(raw_contact: str) -> ResetContact:
    """FR-008 step 1: the same answer for every well-formed contact."""
    return ResetContact(*normalize_contact(raw_contact))


async def verify_reset_otp(
    session: AsyncSession, reset_secret: str, raw_contact: str, raw_code: str
) -> tuple[ResetContact, str]:
    """FR-008 step 2: mock OTP; returns the contact and the token for the cookie."""
    check_mock_otp(raw_code)
    contact = start_reset(raw_contact)
    column = User.email if contact.contact_type == "EMAIL" else User.phone_e164
    async with transaction(session):
        user = await session.scalar(
            select(User).where(column == contact.contact_value, User.status == "ACTIVE")
        )
    if user is None:
        # Unknown or unverified contact: a decoy that no key can ever check.
        token = create_reset_token(
            secrets.token_urlsafe(32), uuid.uuid4(), "", contact.contact_value
        )
    else:
        token = create_reset_token(reset_secret, user.id, user.password_hash, contact.contact_value)
    return contact, token


def _contact_of(user: User, contact_value: str) -> bool:
    return contact_value in (user.email, user.phone_e164)


async def _check_token(session: AsyncSession, reset_secret: str, token: str | None) -> User:
    if not token:
        raise _token_invalid()
    try:
        claims = read_reset_claims(token)
    except InvalidTokenError as exc:
        raise _token_invalid() from exc
    async with transaction(session):
        user = await session.scalar(
            select(User).where(User.id == claims.user_id, User.status == "ACTIVE")
        )
    if user is None or not _contact_of(user, claims.contact_value):
        raise _token_invalid()
    try:
        verify_reset_token(reset_secret, token, user.id, user.password_hash, claims.contact_value)
    except InvalidTokenError as exc:
        raise _token_invalid() from exc
    return user


async def complete_reset(
    session: AsyncSession, reset_secret: str, token: str | None, raw_password: str
) -> uuid.UUID:
    """FR-008 steps 3-4: set the new password and revoke ALL sessions.

    Returns the user's id, so the API can tell whether this browser's own
    auth cookies belong to the same account.
    """
    user = await _check_token(session, reset_secret, token)
    password = validate_password(raw_password)
    # Slow on purpose; in a thread and outside any transaction (NFR-001).
    new_hash = await hash_password_async(password)
    assert token is not None
    contact_value = read_reset_claims(token).contact_value

    async with transaction(session):
        now = await session.scalar(select(func.now()))
        assert now is not None
        # Lock order (design document 4.1): users, then its sessions. Columns
        # are selected (not the User object) so the values are fresh.
        locked = (
            await session.execute(
                select(User.password_hash, User.email, User.phone_e164)
                .where(User.id == user.id)
                .with_for_update(key_share=True)
            )
        ).one_or_none()
        # The password hash and the contact must not have changed since the
        # token was checked; this also makes the token single-use.
        if (
            locked is None
            or locked.password_hash != user.password_hash
            or contact_value not in (locked.email, locked.phone_e164)
        ):
            raise _token_invalid()

        await session.execute(
            update(User).where(User.id == user.id).values(password_hash=new_hash, updated_at=now)
        )
        session_ids = list(
            await session.scalars(
                select(UserSession.session_id)
                .where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
                .order_by(UserSession.session_id)
                .with_for_update()
            )
        )
        await revoke_sessions(session, session_ids, now)
    return user.id
