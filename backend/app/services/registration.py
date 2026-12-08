"""Pending registrations: start and edit before OTP (P3-T03: FR-001, FR-002, BR-005).

A pending registration lives exactly 24 hours from creation (BR-005): the
database sets expires_at = created_at + 24 h and nothing here ever changes
it. Expired rows count as absent everywhere (FR-033 "check on lookup"); the
worker deletes them later.
"""

import uuid
from dataclasses import dataclass
from typing import Literal

from sqlalchemy import ColumnElement, delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.domain.validation import ContactType, normalize_contact, validate_name
from app.models import PendingRegistration, User
from app.security.tokens import token_hash

NextStep = Literal["otp", "password"]


@dataclass(frozen=True)
class RegistrationResult:
    registration: PendingRegistration
    created: bool
    next_step: NextStep


def _not_expired() -> ColumnElement[bool]:
    return PendingRegistration.expires_at > func.now()


async def _account_exists(session: AsyncSession, contact_type: ContactType, value: str) -> bool:
    column = User.email if contact_type == "EMAIL" else User.phone_e164
    found = await session.scalar(select(User.id).where(column == value, User.status == "ACTIVE"))
    return found is not None


async def _find_active_pending(
    session: AsyncSession, contact_type: ContactType, value: str, *, lock: bool = False
) -> PendingRegistration | None:
    query = select(PendingRegistration).where(
        PendingRegistration.contact_type == contact_type,
        PendingRegistration.contact_value == value,
        _not_expired(),
    )
    if lock:
        query = query.with_for_update()
    return await session.scalar(query)


async def _delete_expired(session: AsyncSession, contact_type: ContactType, value: str) -> None:
    # uq_pending_reg_contact is not partial, so an expired row for the same
    # contact must go before an INSERT or UPDATE (design document 3.4).
    await session.execute(
        delete(PendingRegistration).where(
            PendingRegistration.contact_type == contact_type,
            PendingRegistration.contact_value == value,
            PendingRegistration.expires_at <= func.now(),
        )
    )


def next_step(registration: PendingRegistration, continuation_token: str | None) -> NextStep:
    """FR-001: after OTP, a valid continuation cookie goes straight to the password step."""
    if (
        registration.status == "OTP_VERIFIED"
        and continuation_token
        and registration.continuation_token_hash == token_hash(continuation_token)
    ):
        return "password"
    return "otp"


async def start_registration(
    session: AsyncSession, raw_name: str, raw_contact: str, continuation_token: str | None
) -> RegistrationResult:
    """FR-001: create a PENDING_OTP registration, or continue the existing one."""
    name = validate_name(raw_name)
    contact_type, contact_value = normalize_contact(raw_contact)

    for attempt in (1, 2):
        try:
            async with transaction(session):
                return await _start(session, name, contact_type, contact_value, continuation_token)
        except IntegrityError:
            # Another request created the same contact at the same moment; the
            # second attempt finds that row and continues it instead.
            if attempt == 2:
                raise
    raise AssertionError("unreachable")


async def _start(
    session: AsyncSession,
    name: str,
    contact_type: ContactType,
    contact_value: str,
    continuation_token: str | None,
) -> RegistrationResult:
    if await _account_exists(session, contact_type, contact_value):
        # The user is sent to login or password recovery instead (FR-001).
        raise AppError(409, "ACCOUNT_EXISTS", {"contact_type": contact_type})

    existing = await _find_active_pending(session, contact_type, contact_value)
    if existing is not None:
        # No new row; the previous name is kept (FR-001 alternative flow).
        return RegistrationResult(existing, False, next_step(existing, continuation_token))

    await _delete_expired(session, contact_type, contact_value)
    registration = PendingRegistration(
        name=name, contact_type=contact_type, contact_value=contact_value
    )
    session.add(registration)
    await session.flush()
    # Read back the values the database filled in (id, status, timestamps).
    await session.refresh(registration)
    return RegistrationResult(registration, True, "otp")


async def edit_registration(
    session: AsyncSession,
    registration_id: uuid.UUID,
    raw_name: str | None,
    raw_contact: str | None,
    continuation_token: str | None,
) -> RegistrationResult:
    """FR-002: change the name and/or the contact before OTP; the deadline stays."""
    if raw_name is None and raw_contact is None:
        raise AppError(422, "VALIDATION_ERROR", {"reason": "nothing to change"})
    name = validate_name(raw_name) if raw_name is not None else None
    contact = normalize_contact(raw_contact) if raw_contact is not None else None

    try:
        async with transaction(session):
            registration = await session.scalar(
                select(PendingRegistration)
                .where(PendingRegistration.id == registration_id, _not_expired())
                .with_for_update()
            )
            if registration is None:
                raise AppError(404, "REGISTRATION_NOT_FOUND")
            if registration.status != "PENDING_OTP":
                # FR-002 precondition: only before OTP. Once verified, the
                # contact is proven and only the password step remains.
                raise AppError(409, "REGISTRATION_ALREADY_VERIFIED")

            if name is not None:
                registration.name = name

            if contact is not None and contact != (
                registration.contact_type,
                registration.contact_value,
            ):
                contact_type, contact_value = contact
                await _check_contact_free(session, registration.id, contact_type, contact_value)
                await _delete_expired(session, contact_type, contact_value)
                # The old contact is released and OTP starts again for the new one.
                registration.contact_type = contact_type
                registration.contact_value = contact_value

            await session.flush()
            await session.refresh(registration)
            return RegistrationResult(
                registration, False, next_step(registration, continuation_token)
            )
    except IntegrityError as exc:
        # Taken by a concurrent registration between the check and the update.
        raise AppError(409, "CONTACT_TAKEN") from exc


async def _check_contact_free(
    session: AsyncSession, own_id: uuid.UUID, contact_type: ContactType, value: str
) -> None:
    if await _account_exists(session, contact_type, value):
        raise AppError(409, "CONTACT_TAKEN", {"contact_type": contact_type})
    other = await session.scalar(
        select(PendingRegistration.id).where(
            PendingRegistration.contact_type == contact_type,
            PendingRegistration.contact_value == value,
            PendingRegistration.id != own_id,
            _not_expired(),
        )
    )
    if other is not None:
        raise AppError(409, "CONTACT_TAKEN", {"contact_type": contact_type})
