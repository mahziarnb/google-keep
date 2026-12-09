"""Profile: name and contacts (P4-T01 to P4-T03: FR-009 to FR-013,
BR-001, BR-003, BR-004, BR-008, BR-009, UC-002).

Contact changes follow design document 3.4:

* A request needs the current password and is stored in
  contact_change_requests for a fixed 24 hours, without reserving the new
  value: another account may still take it. A new request of the same type
  replaces the old one with a fresh 24-hour window (INSERT ... ON CONFLICT).
* Expired requests of the user are deleted before every read (FR-033).
* The final OTP step locks the users row FOR UPDATE (design document 4.1:
  FOR UPDATE only when email or phone_e164 changes) and relies on the UNIQUE
  constraints: a value taken in the meantime is 409 CONTACT_TAKEN and the
  profile stays as it was. Until then the old contact keeps working.
* Removing a contact also locks users FOR UPDATE; chk_users_at_least_one_contact
  is the last line of defence behind the LAST_CONTACT check (BR-009).

Passwords are checked with Argon2id in a thread and outside any transaction
(NFR-001); inside the transaction the stored hash is re-read under the lock,
so a password changed in the meantime cannot be used.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy import delete, func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.errors import AppError
from app.db import transaction
from app.domain.validation import ContactType, normalize_email, normalize_mobile, validate_name
from app.models import ContactChangeRequest, User
from app.security.passwords import verify_password_async
from app.services.registration import check_mock_otp

ContactKind = Literal["email", "phone"]
KIND_TO_TYPE: dict[ContactKind, ContactType] = {"email": "EMAIL", "phone": "PHONE"}

# Fresh 24-hour window for a replacing request (design document 3.4); the
# same expression as the column default, so chk_contact_change_expires holds.
_NOW_PLUS_24_HOURS = text("now() + interval '24 hours'")


@dataclass(frozen=True)
class PendingContact:
    value: str
    expires_at: datetime


@dataclass(frozen=True)
class Profile:
    name: str
    email: str | None
    phone: str | None
    # Storage key of the profile picture (P4-T04), never sent to clients.
    avatar_key: str | None
    # FR-009 step 2: shown apart, as "waiting for confirmation".
    pending: dict[ContactType, PendingContact]


def wrong_password() -> AppError:
    return AppError(422, "WRONG_PASSWORD", {"field": "current_password"})


def _column(contact_type: ContactType) -> InstrumentedAttribute[str | None]:
    return User.email if contact_type == "EMAIL" else User.phone_e164


def _normalize(contact_type: ContactType, raw_value: str) -> str:
    return normalize_email(raw_value) if contact_type == "EMAIL" else normalize_mobile(raw_value)


async def _drop_expired(session: AsyncSession, user_id: uuid.UUID) -> None:
    await session.execute(
        delete(ContactChangeRequest).where(
            ContactChangeRequest.user_id == user_id,
            ContactChangeRequest.expires_at <= func.now(),
        )
    )


async def _read_profile(session: AsyncSession, user_id: uuid.UUID) -> Profile:
    """Inside an open transaction, after _drop_expired."""
    row = (
        await session.execute(
            select(User.name, User.email, User.phone_e164, User.avatar_url).where(
                User.id == user_id
            )
        )
    ).one()
    requests = await session.execute(
        select(
            ContactChangeRequest.contact_type,
            ContactChangeRequest.new_contact_value,
            ContactChangeRequest.expires_at,
        ).where(ContactChangeRequest.user_id == user_id)
    )
    pending: dict[ContactType, PendingContact] = {
        r.contact_type: PendingContact(r.new_contact_value, r.expires_at) for r in requests
    }
    return Profile(row.name, row.email, row.phone_e164, row.avatar_url, pending)


async def get_profile(session: AsyncSession, user_id: uuid.UUID) -> Profile:
    """FR-009: the profile, with any live pending request shown apart."""
    async with transaction(session):
        await _drop_expired(session, user_id)
        return await _read_profile(session, user_id)


async def rename(session: AsyncSession, user_id: uuid.UUID, raw_name: str) -> Profile:
    """FR-009 step 3: a new name under BR-001 (trimmed, 2 to 50 letters)."""
    name = validate_name(raw_name)
    async with transaction(session):
        await session.execute(
            update(User).where(User.id == user_id).values(name=name, updated_at=func.now())
        )
        await _drop_expired(session, user_id)
        return await _read_profile(session, user_id)


async def _lock_user(
    session: AsyncSession, user_id: uuid.UUID, *, key_share: bool
) -> tuple[str, str | None, str | None]:
    """Lock the users row; returns (password_hash, email, phone_e164)."""
    row = (
        await session.execute(
            select(User.password_hash, User.email, User.phone_e164)
            .where(User.id == user_id, User.status == "ACTIVE")
            .with_for_update(key_share=key_share)
        )
    ).one_or_none()
    if row is None:
        raise AppError(401, "UNAUTHORIZED")
    return row.password_hash, row.email, row.phone_e164


async def _check_password(user: User, password: str) -> str:
    """Verify outside any transaction; returns the hash that was checked."""
    checked_hash = user.password_hash
    if not await verify_password_async(checked_hash, password):
        raise wrong_password()
    return checked_hash


async def request_contact_change(
    session: AsyncSession,
    user: User,
    contact_type: ContactType,
    current_password: str,
    raw_value: str,
) -> Profile:
    """FR-010 / FR-011 steps 1-3 (BR-008): a 24-hour request, no reservation."""
    value = _normalize(contact_type, raw_value)
    checked_hash = await _check_password(user, current_password)

    async with transaction(session):
        # Only read the contacts here (FOR NO KEY UPDATE, design document 4.1):
        # the users row itself does not change yet.
        locked_hash, email, phone = await _lock_user(session, user.id, key_share=True)
        if locked_hash != checked_hash:
            raise wrong_password()
        if value == (email if contact_type == "EMAIL" else phone):
            raise AppError(422, "SAME_CONTACT", {"field": "value"})
        taken = await session.scalar(
            select(User.id).where(
                _column(contact_type) == value, User.id != user.id, User.status == "ACTIVE"
            )
        )
        if taken is not None:
            raise AppError(409, "CONTACT_TAKEN", {"field": "value"})

        await _drop_expired(session, user.id)
        upsert = insert(ContactChangeRequest).values(
            user_id=user.id, contact_type=contact_type, new_contact_value=value
        )
        await session.execute(
            upsert.on_conflict_do_update(
                constraint="uq_contact_change_user_type",
                set_={
                    "new_contact_value": upsert.excluded.new_contact_value,
                    "created_at": func.now(),
                    "expires_at": _NOW_PLUS_24_HOURS,
                },
            )
        )
        return await _read_profile(session, user.id)


async def pending_contact(
    session: AsyncSession, user_id: uuid.UUID, contact_type: ContactType
) -> str | None:
    """ "TYPE:value" of a live request, for the OTP rate-limit bucket."""
    async with transaction(session):
        value = await session.scalar(
            select(ContactChangeRequest.new_contact_value).where(
                ContactChangeRequest.user_id == user_id,
                ContactChangeRequest.contact_type == contact_type,
                ContactChangeRequest.expires_at > func.now(),
            )
        )
    return f"{contact_type}:{value}" if value is not None else None


async def verify_contact_change(
    session: AsyncSession, user_id: uuid.UUID, contact_type: ContactType, raw_code: str
) -> Profile:
    """FR-010 / FR-011 steps 4-5 (UC-002): mock OTP, then the atomic switch."""
    check_mock_otp(raw_code)
    taken = False
    async with transaction(session):
        # FOR UPDATE: email or phone_e164 changes (design document 4.1).
        await _lock_user(session, user_id, key_share=False)
        await _drop_expired(session, user_id)
        request = await session.scalar(
            select(ContactChangeRequest)
            .where(
                ContactChangeRequest.user_id == user_id,
                ContactChangeRequest.contact_type == contact_type,
            )
            .with_for_update()
        )
        if request is None:
            raise AppError(404, "CONTACT_REQUEST_NOT_FOUND")

        try:
            # A savepoint, so a UNIQUE violation keeps the outer transaction.
            async with session.begin_nested():
                await session.execute(
                    update(User)
                    .where(User.id == user_id)
                    .values(
                        {
                            _column(contact_type): request.new_contact_value,
                            User.updated_at: func.now(),
                        }
                    )
                )
        except IntegrityError as exc:
            if not any(c in str(exc.orig) for c in ("users_email_key", "users_phone_e164_key")):
                raise
            # Another account took the value first: the profile stays as it
            # was and the request, which can never succeed, is removed.
            taken = True
        await session.delete(request)
        await session.flush()
        if not taken:
            return await _read_profile(session, user_id)
    raise AppError(409, "CONTACT_TAKEN", {"field": "value"})


async def cancel_contact_change(
    session: AsyncSession, user_id: uuid.UUID, contact_type: ContactType
) -> Profile:
    """FR-013: drop the pending request; verified contacts do not change."""
    async with transaction(session):
        await _drop_expired(session, user_id)
        deleted = await session.scalar(
            delete(ContactChangeRequest)
            .where(
                ContactChangeRequest.user_id == user_id,
                ContactChangeRequest.contact_type == contact_type,
            )
            .returning(ContactChangeRequest.id)
        )
        if deleted is None:
            raise AppError(404, "CONTACT_REQUEST_NOT_FOUND")
        return await _read_profile(session, user_id)


async def remove_contact(
    session: AsyncSession, user: User, contact_type: ContactType, current_password: str
) -> Profile:
    """FR-012 (BR-009): remove email or mobile if another verified one stays.

    A pending request does not count as the other contact.
    """
    checked_hash = await _check_password(user, current_password)
    async with transaction(session):
        locked_hash, email, phone = await _lock_user(session, user.id, key_share=False)
        if locked_hash != checked_hash:
            raise wrong_password()
        current, other = (email, phone) if contact_type == "EMAIL" else (phone, email)
        if current is None:
            raise AppError(404, "CONTACT_NOT_SET")
        if other is None:
            raise AppError(409, "LAST_CONTACT")
        await session.execute(
            update(User)
            .where(User.id == user.id)
            .values({_column(contact_type): None, User.updated_at: func.now()})
        )
        await _drop_expired(session, user.id)
        return await _read_profile(session, user.id)
