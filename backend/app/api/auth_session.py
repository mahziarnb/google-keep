"""Login, refresh and the current user (P3-T05 to P3-T07: FR-004, FR-005, BR-007).

POST /api/auth/login    {contact, password}: creates a session; sets the
                        access_token (Path /api, 15 minutes) and
                        refresh_token (Path /api/auth, 7 days) cookies
POST /api/auth/refresh  rotates the refresh token; new cookies, 204
GET  /api/auth/me       the logged-in user (also the client's probe before
                        a refresh, design document 3.1)

Tokens never appear in a body (NFR-002).
"""

from fastapi import APIRouter, Cookie, Depends, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError, error_response
from app.db import get_session
from app.models import User
from app.security.cookies import REFRESH_COOKIE, clear_auth_cookies, set_auth_cookies
from app.security.deps import CurrentUser, current_user
from app.services.auth_session import login, refresh_session

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    # Email or Iranian mobile in one field, like registration.
    contact: str
    password: str


class LoginUserOut(BaseModel):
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
) -> LoginOut:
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
    return LoginUserOut(name=user.name, email=user.email, phone=user.phone_e164)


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
