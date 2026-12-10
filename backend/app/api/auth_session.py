"""Login, refresh, logout and password change (P3-T05 to P3-T08).

FR-004 to FR-007, BR-007.

POST /api/auth/login    {contact, password}: creates a session; sets the
                        access_token (Path /api, 15 minutes) and
                        refresh_token (Path /api/auth, 7 days) cookies
POST /api/auth/refresh  rotates the refresh token; new cookies, 204
GET  /api/auth/me       the logged-in user (also the client's probe before
                        a refresh, design document 3.1)
POST /api/auth/logout   revokes the current session only; clears cookies, 204
POST /api/auth/password {current_password, new_password}: revokes the other
                        sessions; new cookies for this one, 204

Login is rate limited in the "login" scope (NFR-011, P3-T10).

Tokens never appear in a body (NFR-002).
"""

import uuid

from fastapi import APIRouter, Cookie, Depends, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError, error_response
from app.core.ratelimit import (
    RateLimiter,
    client_ip,
    get_rate_limiter,
    limit_contact,
    user_password_key,
)
from app.db import get_session
from app.models import User
from app.security.cookies import REFRESH_COOKIE, clear_auth_cookies, set_auth_cookies
from app.security.deps import CurrentUser, current_user
from app.services.auth_session import change_password, login, logout, refresh_session

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    # Email or Iranian mobile in one field, like registration.
    contact: str
    password: str


class LoginUserOut(BaseModel):
    # The client keys its unsaved-note drafts by this id (P5-T12, design
    # document 4.6). It is not a secret: it only names the signed-in user.
    id: uuid.UUID
    name: str
    email: str | None
    phone: str | None


class LoginOut(BaseModel):
    user: LoginUserOut


@router.post("/login", response_model=LoginOut)
async def login_endpoint(
    body: LoginIn,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> LoginOut:
    limiter.hit("login", ip=client_ip(request), contact=limit_contact(body.contact))
    result = await login(
        session,
        request.app.state.settings.jwt_secret,
        body.contact,
        body.password,
        request.headers.get("user-agent"),
    )
    set_auth_cookies(response, result.access_token, result.refresh_token, result.refresh_expires_at)
    return LoginOut(user=_user_out(result.user))


def _user_out(user: User) -> LoginUserOut:
    return LoginUserOut(id=user.id, name=user.name, email=user.email, phone=user.phone_e164)


@router.post("/refresh", status_code=204)
async def refresh(
    request: Request,
    session: AsyncSession = Depends(get_session),
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE.name),
) -> Response:
    try:
        result = await refresh_session(
            session, request.app.state.settings.jwt_secret, refresh_token
        )
    except AppError as exc:
        # Every refresh failure ends the browser's login (design document 3.1).
        failed: JSONResponse = error_response(exc.status_code, exc.code, exc.detail)
        clear_auth_cookies(failed)
        return failed
    response = Response(status_code=204)
    set_auth_cookies(response, result.access_token, result.refresh_token, result.refresh_expires_at)
    return response


@router.get("/me", response_model=LoginOut)
async def me(auth: CurrentUser = Depends(current_user)) -> LoginOut:
    return LoginOut(user=_user_out(auth.user))


@router.post("/logout", status_code=204)
async def logout_endpoint(
    session: AsyncSession = Depends(get_session),
    auth: CurrentUser = Depends(current_user),
) -> Response:
    # FR-006: the revocation is committed first, then the cookies go.
    await logout(session, auth.session_id)
    response = Response(status_code=204)
    clear_auth_cookies(response)
    return response


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str


@router.post("/password", status_code=204)
async def change_password_endpoint(
    body: ChangePasswordIn,
    request: Request,
    session: AsyncSession = Depends(get_session),
    auth: CurrentUser = Depends(current_user),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> Response:
    limiter.hit("login", ip=client_ip(request), contact=user_password_key(auth.id))
    result = await change_password(
        session,
        request.app.state.settings.jwt_secret,
        auth.user,
        auth.session_id,
        body.current_password,
        body.new_password,
    )
    response = Response(status_code=204)
    set_auth_cookies(response, result.access_token, result.refresh_token, result.refresh_expires_at)
    return response
