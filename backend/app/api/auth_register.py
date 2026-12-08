"""Registration, before the OTP step (P3-T03: FR-001, FR-002, BR-005, UC-001).

POST  /api/auth/register                    start, or continue an existing one
PATCH /api/auth/register/{registration_id}  edit name or contact, only before OTP

The registration id in the answer is what the OTP step (P3-T04) and the
edit step use. Tokens never appear in a body; the continuation token after
the OTP step is only an HttpOnly cookie (NFR-002).
"""

import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Cookie, Depends, Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.security.cookies import REGISTRATION_COOKIE
from app.services.registration import (
    RegistrationResult,
    edit_registration,
    start_registration,
)

router = APIRouter(prefix="/auth/register", tags=["auth"])


class StartRegistrationIn(BaseModel):
    name: str
    # Email or Iranian mobile in one field (exactly one contact, FR-001).
    contact: str


class EditRegistrationIn(BaseModel):
    name: str | None = None
    contact: str | None = None


class RegistrationOut(BaseModel):
    registration_id: uuid.UUID
    name: str
    contact_type: Literal["EMAIL", "PHONE"]
    contact_value: str
    status: Literal["PENDING_OTP", "OTP_VERIFIED"]
    expires_at: datetime
    # Where the client goes next: the OTP page or the password page.
    next: Literal["otp", "password"]


def _out(result: RegistrationResult) -> RegistrationOut:
    reg = result.registration
    return RegistrationOut(
        registration_id=reg.id,
        name=reg.name,
        contact_type=reg.contact_type,
        contact_value=reg.contact_value,
        status=reg.status,
        expires_at=reg.expires_at,
        next=result.next_step,
    )


@router.post("", response_model=RegistrationOut)
async def start(
    body: StartRegistrationIn,
    response: Response,
    session: AsyncSession = Depends(get_session),
    registration_token: str | None = Cookie(default=None, alias=REGISTRATION_COOKIE.name),
) -> RegistrationOut:
    result = await start_registration(session, body.name, body.contact, registration_token)
    # 201 for a new registration, 200 when an existing one continues.
    response.status_code = 201 if result.created else 200
    return _out(result)


@router.patch("/{registration_id}", response_model=RegistrationOut)
async def edit(
    registration_id: uuid.UUID,
    body: EditRegistrationIn,
    session: AsyncSession = Depends(get_session),
    registration_token: str | None = Cookie(default=None, alias=REGISTRATION_COOKIE.name),
) -> RegistrationOut:
    result = await edit_registration(
        session, registration_id, body.name, body.contact, registration_token
    )
    return _out(result)
