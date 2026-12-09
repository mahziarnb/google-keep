"""Password recovery (P3-T09: FR-008, BR-006, BR-007).

POST /api/auth/password-reset           {contact}        step 1 (OTP page)
POST /api/auth/password-reset/otp       {contact, code}  mock OTP; sets the
                                                         reset_token cookie
POST /api/auth/password-reset/password  {password}       new password; every
                                                         session is revoked

Steps 1 and 2 answer the same way whether or not the contact has an account
(A-27); only a real account's token is ever accepted in step 3.

The reset token lives 10 minutes, only in an HttpOnly cookie on
/api/auth/password-reset (design document 3.1). Rate limits (NFR-011,
P3-T10): the "recovery" scope for start and password, "otp" for the OTP.
"""

import uuid
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Cookie, Depends, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError, error_response
from app.core.ratelimit import RateLimiter, client_ip, get_rate_limiter, limit_contact
from app.db import get_session, transaction
from app.models import SessionRefreshToken, UserSession
from app.security.cookies import (
    ACCESS_COOKIE,
    REFRESH_COOKIE,
    RESET_COOKIE,
    clear_auth_cookies,
    clear_cookie,
    set_token_cookie,
)
from app.security.tokens import (
    RESET_TOKEN_TTL,
    InvalidTokenError,
    decode_access_token,
    token_hash,
)
from app.services.password_reset import complete_reset, start_reset, verify_reset_otp

router = APIRouter(prefix="/auth/password-reset", tags=["auth"])


class StartResetIn(BaseModel):
    contact: str


class ResetOtpIn(BaseModel):
    contact: str
    code: str


class NewPasswordIn(BaseModel):
    password: str


class ResetStepOut(BaseModel):
    contact_type: Literal["EMAIL", "PHONE"]
    contact_value: str
    next: Literal["otp", "password"]


class ResetDoneOut(BaseModel):
    # Every session was revoked; the user logs in again (FR-008).
    next: Literal["login"]


@router.post("", response_model=ResetStepOut)
async def start(
    body: StartResetIn,
    request: Request,
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> ResetStepOut:
    limiter.hit("recovery", ip=client_ip(request), contact=limit_contact(body.contact))
    target = start_reset(body.contact)
    return ResetStepOut(
        contact_type=target.contact_type, contact_value=target.contact_value, next="otp"
    )


@router.post("/otp", response_model=ResetStepOut)
async def verify(
    body: ResetOtpIn,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> ResetStepOut:
    limiter.hit("otp", ip=client_ip(request), contact=limit_contact(body.contact))
    target, token = await verify_reset_otp(
        session, request.app.state.settings.reset_secret, body.contact, body.code
    )
    set_token_cookie(response, RESET_COOKIE, token, int(RESET_TOKEN_TTL.total_seconds()))
    return ResetStepOut(
        contact_type=target.contact_type, contact_value=target.contact_value, next="password"
    )


async def _browser_belongs_to(
    session: AsyncSession,
    jwt_secret: str,
    user_id: uuid.UUID,
    access_token: str | None,
    refresh_token: str | None,
) -> bool:
    """Design document 3.1 step 3: are this browser's auth cookies the same
    user's? Their sessions are already revoked; this only decides whether
    the now useless cookies are cleared too."""
    if access_token:
        try:
            # Any age: an expired access token still tells whose browser it is.
            claims = decode_access_token(
                jwt_secret, access_token, now=datetime.min.replace(tzinfo=UTC)
            )
            return claims.user_id == user_id
        except InvalidTokenError:
            pass
    if refresh_token:
        async with transaction(session):
            owner = await session.scalar(
                select(UserSession.user_id)
                .join(SessionRefreshToken)
                .where(SessionRefreshToken.token_hash == token_hash(refresh_token))
            )
        return owner == user_id
    return False


@router.post("/password", response_model=ResetDoneOut)
async def set_password(
    body: NewPasswordIn,
    request: Request,
    session: AsyncSession = Depends(get_session),
    limiter: RateLimiter = Depends(get_rate_limiter),
    reset_token: str | None = Cookie(default=None, alias=RESET_COOKIE.name),
    access_token: str | None = Cookie(default=None, alias=ACCESS_COOKIE.name),
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE.name),
) -> ResetDoneOut | JSONResponse:
    limiter.hit("recovery", ip=client_ip(request))
    settings = request.app.state.settings
    try:
        user_id = await complete_reset(session, settings.reset_secret, reset_token, body.password)
    except AppError as exc:
        if exc.code != "RESET_TOKEN_INVALID":
            raise
        failed = error_response(exc.status_code, exc.code, exc.detail)
        clear_cookie(failed, RESET_COOKIE)
        return failed

    response = JSONResponse(ResetDoneOut(next="login").model_dump())
    clear_cookie(response, RESET_COOKIE)
    if await _browser_belongs_to(
        session, settings.jwt_secret, user_id, access_token, refresh_token
    ):
        clear_auth_cookies(response)
    return response
