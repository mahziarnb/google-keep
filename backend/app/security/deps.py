"""Authentication for protected endpoints (P3-T06: FR-005, NFR-003, NFR-010).

`current_user` is the FastAPI dependency every protected endpoint uses:

1. the access_token cookie must be a valid HS256 JWT of type "access" that
   has not expired (15 minutes, BR-007);
2. the session it names must exist in the database, belong to the same user,
   not be revoked and not be past its 30-day absolute end, and the account
   must be ACTIVE.

Step 2 runs on every request (ADR-006): a revoked session is refused at once,
even while its JWT is still valid. Any failure is 401 UNAUTHORIZED; the
client then tries POST /api/auth/refresh once (design document 3.1).
"""

import uuid
from dataclasses import dataclass

from fastapi import Cookie, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import get_session, transaction
from app.models import User, UserSession
from app.security.cookies import ACCESS_COOKIE
from app.security.tokens import InvalidTokenError, decode_access_token


@dataclass(frozen=True)
class CurrentUser:
    user: User
    session_id: uuid.UUID

    @property
    def id(self) -> uuid.UUID:
        return self.user.id


def unauthorized() -> AppError:
    return AppError(401, "UNAUTHORIZED")


async def load_current_user(
    session: AsyncSession, jwt_secret: str, access_token: str | None
) -> CurrentUser:
    if not access_token:
        raise unauthorized()
    try:
        claims = decode_access_token(jwt_secret, access_token)
    except InvalidTokenError as exc:
        raise unauthorized() from exc

    async with transaction(session):
        user = await session.scalar(
            select(User)
            .join(UserSession, UserSession.user_id == User.id)
            .where(
                UserSession.session_id == claims.session_id,
                # Ownership: the session must belong to the user in the token.
                User.id == claims.user_id,
                UserSession.revoked_at.is_(None),
                UserSession.absolute_expires_at > func.now(),
                User.status == "ACTIVE",
            )
        )
    if user is None:
        raise unauthorized()
    return CurrentUser(user, claims.session_id)


async def current_user(
    request: Request,
    session: AsyncSession = Depends(get_session),
    access_token: str | None = Cookie(default=None, alias=ACCESS_COOKIE.name),
) -> CurrentUser:
    return await load_current_user(session, request.app.state.settings.jwt_secret, access_token)
