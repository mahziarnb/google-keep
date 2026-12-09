"""Login (P3-T05: FR-004, BR-007).

POST /api/auth/login  {contact, password}  creates a session; sets the
access_token (Path /api, 15 minutes) and refresh_token (Path /api/auth,
7 days) cookies. Tokens never appear in the body (NFR-002).
"""

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.security.cookies import set_auth_cookies
from app.services.auth_session import login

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
    user = result.user
    return LoginOut(user=LoginUserOut(name=user.name, email=user.email, phone=user.phone_e164))
