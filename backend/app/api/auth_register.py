"""Registration (P3-T03, P3-T04: FR-001 to FR-003, BR-005, BR-006, UC-001).

POST  /api/auth/register                        start, or continue an existing one
PATCH /api/auth/register/{registration_id}      edit name or contact, only before OTP
POST  /api/auth/register/{registration_id}/otp  mock OTP; sets the continuation cookie
GET   /api/auth/register/current                the registration the cookie points to
POST  /api/auth/register/password               set the password; creates the account

Every POST and PATCH here is rate limited (NFR-011, P3-T10): the
"register" scope for start, edit and password, the "otp" scope for the OTP.

Tokens never appear in a body; the continuation token after the OTP step is
only an HttpOnly cookie on /api/auth/register (NFR-002), valid until the
registration's fixed 24-hour deadline (BR-005).
"""

import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Cookie, Depends, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError, error_response
from app.core.ratelimit import RateLimiter, client_ip, get_rate_limiter, limit_contact
from app.db import get_session
from app.security.cookies import REGISTRATION_COOKIE, clear_cookie, set_expiring_cookie
from app.services.registration import (
    RegistrationResult,
    complete_registration,
    edit_registration,
    find_by_continuation_token,
    registration_contact,
    start_registration,
    verify_otp,
)

router = APIRouter(prefix="/auth/register", tags=["auth"])


class StartRegistrationIn(BaseModel):
    name: str
    # Email or Iranian mobile in one field (exactly one contact, FR-001).
    contact: str


class EditRegistrationIn(BaseModel):
    name: str | None = None
    contact: str | None = None


class VerifyOtpIn(BaseModel):
    code: str


class SetPasswordIn(BaseModel):
    password: str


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
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    limiter: RateLimiter = Depends(get_rate_limiter),
    registration_token: str | None = Cookie(default=None, alias=REGISTRATION_COOKIE.name),
) -> RegistrationOut:
    limiter.hit("register", ip=client_ip(request), contact=limit_contact(body.contact))
    result = await start_registration(session, body.name, body.contact, registration_token)
    # 201 for a new registration, 200 when an existing one continues.
    response.status_code = 201 if result.created else 200
    return _out(result)


@router.patch("/{registration_id}", response_model=RegistrationOut)
async def edit(
    registration_id: uuid.UUID,
    body: EditRegistrationIn,
    request: Request,
    session: AsyncSession = Depends(get_session),
    limiter: RateLimiter = Depends(get_rate_limiter),
    registration_token: str | None = Cookie(default=None, alias=REGISTRATION_COOKIE.name),
) -> RegistrationOut:
    limiter.hit("register", ip=client_ip(request), contact=limit_contact(body.contact))
    result = await edit_registration(
        session, registration_id, body.name, body.contact, registration_token
    )
    return _out(result)


class AccountCreatedOut(BaseModel):
    name: str
    contact_type: Literal["EMAIL", "PHONE"]
    contact_value: str
    # No session is created here; the client goes to the login page (FR-004).
    next: Literal["login"]


# Errors after which the continuation cookie can never work again.
_DROP_COOKIE_CODES = ("REGISTRATION_TOKEN_INVALID", "CONTACT_TAKEN")


def _error_without_cookie(exc: AppError) -> JSONResponse:
    response = error_response(exc.status_code, exc.code, exc.detail, exc.headers)
    clear_cookie(response, REGISTRATION_COOKIE)
    return response


@router.post("/{registration_id}/otp", response_model=RegistrationOut)
async def verify(
    registration_id: uuid.UUID,
    body: VerifyOtpIn,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> RegistrationOut:
    contact = await registration_contact(session, registration_id)
    limiter.hit("otp", ip=client_ip(request), contact=contact)
    verified = await verify_otp(session, registration_id, body.code)
    registration = verified.registration
    set_expiring_cookie(
        response, REGISTRATION_COOKIE, verified.continuation_token, registration.expires_at
    )
    return _out(RegistrationResult(registration, False, "password"))


@router.get("/current", response_model=RegistrationOut)
async def current(
    session: AsyncSession = Depends(get_session),
    registration_token: str | None = Cookie(default=None, alias=REGISTRATION_COOKIE.name),
) -> RegistrationOut | JSONResponse:
    """UC-001 step 3: back within 24 hours with a valid cookie: the password step."""
    try:
        registration = await find_by_continuation_token(session, registration_token)
    except AppError as exc:
        return _error_without_cookie(exc)
    return _out(RegistrationResult(registration, False, "password"))


@router.post("/password", status_code=201, response_model=AccountCreatedOut)
async def set_password(
    body: SetPasswordIn,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    limiter: RateLimiter = Depends(get_rate_limiter),
    registration_token: str | None = Cookie(default=None, alias=REGISTRATION_COOKIE.name),
) -> AccountCreatedOut | JSONResponse:
    limiter.hit("register", ip=client_ip(request))
    try:
        user = await complete_registration(session, registration_token, body.password)
    except AppError as exc:
        if exc.code in _DROP_COOKIE_CODES:
            return _error_without_cookie(exc)
        raise
    # UC-001: the pending row is gone, and so is the continuation cookie.
    clear_cookie(response, REGISTRATION_COOKIE)
    is_email = user.email is not None
    return AccountCreatedOut(
        name=user.name,
        contact_type="EMAIL" if is_email else "PHONE",
        contact_value=user.email if user.email is not None else str(user.phone_e164),
        next="login",
    )
