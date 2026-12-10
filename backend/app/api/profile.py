"""Profile endpoints (P4-T01 to P4-T03: FR-009 to FR-013, UC-002).

GET    /api/profile                                 the profile and any pending requests
PATCH  /api/profile                    {name}       rename (BR-001)
POST   /api/profile/contacts/{kind}    {current_password, value}
                                                    start adding or changing email/phone
POST   /api/profile/contacts/{kind}/verify  {code}  mock OTP; switches atomically
DELETE /api/profile/contacts/{kind}/request         cancel the pending request (FR-013)
POST   /api/profile/contacts/{kind}/remove  {current_password}
                                                    remove email or phone (FR-012)

{kind} is "email" or "phone". Every endpoint needs a live session
(`current_user`) and answers with the whole profile, so the page can redraw
from one response. Starting and verifying a request count against the
"otp" rate-limit scope (NFR-011), keyed by the new contact. Every endpoint that
checks the current password also counts against the "login" scope, keyed by
the user (A-45).
"""

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ratelimit import (
    RateLimiter,
    client_ip,
    get_rate_limiter,
    limit_contact,
    user_password_key,
)
from app.db import get_session
from app.security.deps import CurrentUser, current_user
from app.services.avatar import avatar_version
from app.services.profile import (
    KIND_TO_TYPE,
    ContactKind,
    Profile,
    cancel_contact_change,
    get_profile,
    pending_contact,
    remove_contact,
    rename,
    request_contact_change,
    verify_contact_change,
)

router = APIRouter(prefix="/profile", tags=["profile"])


class RenameIn(BaseModel):
    name: str


class ContactChangeIn(BaseModel):
    current_password: str
    value: str


class VerifyContactIn(BaseModel):
    code: str


class RemoveContactIn(BaseModel):
    current_password: str


class PendingOut(BaseModel):
    value: str
    expires_at: datetime


class ProfileOut(BaseModel):
    name: str
    email: str | None
    phone: str | None
    # Where the client loads the picture (FR-014), or null. The query part
    # changes with every new picture, so a cached old one is never shown.
    avatar_url: str | None
    # Waiting for the OTP step; the verified contacts above still apply.
    pending_email: PendingOut | None
    pending_phone: PendingOut | None


def avatar_path(key: str | None) -> str | None:
    version = avatar_version(key)
    return f"/api/profile/avatar?v={version}" if version else None


def profile_out(profile: Profile) -> ProfileOut:
    def pending(contact_type: Literal["EMAIL", "PHONE"]) -> PendingOut | None:
        p = profile.pending.get(contact_type)
        return PendingOut(value=p.value, expires_at=p.expires_at) if p else None

    return ProfileOut(
        name=profile.name,
        email=profile.email,
        phone=profile.phone,
        avatar_url=avatar_path(profile.avatar_key),
        pending_email=pending("EMAIL"),
        pending_phone=pending("PHONE"),
    )


@router.get("", response_model=ProfileOut)
async def read(
    session: AsyncSession = Depends(get_session),
    auth: CurrentUser = Depends(current_user),
) -> ProfileOut:
    return profile_out(await get_profile(session, auth.id))


@router.patch("", response_model=ProfileOut)
async def update_name(
    body: RenameIn,
    session: AsyncSession = Depends(get_session),
    auth: CurrentUser = Depends(current_user),
) -> ProfileOut:
    return profile_out(await rename(session, auth.id, body.name))


@router.post("/contacts/{kind}", response_model=ProfileOut, status_code=201)
async def start_change(
    kind: ContactKind,
    body: ContactChangeIn,
    request: Request,
    session: AsyncSession = Depends(get_session),
    auth: CurrentUser = Depends(current_user),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> ProfileOut:
    contact_type = KIND_TO_TYPE[kind]
    limiter.hit("otp", ip=client_ip(request), contact=limit_contact(body.value))
    limiter.hit("login", ip=client_ip(request), contact=user_password_key(auth.id))
    return profile_out(
        await request_contact_change(
            session, auth.user, contact_type, body.current_password, body.value
        )
    )


@router.post("/contacts/{kind}/verify", response_model=ProfileOut)
async def verify_change(
    kind: ContactKind,
    body: VerifyContactIn,
    request: Request,
    session: AsyncSession = Depends(get_session),
    auth: CurrentUser = Depends(current_user),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> ProfileOut:
    contact_type = KIND_TO_TYPE[kind]
    contact = await pending_contact(session, auth.id, contact_type)
    limiter.hit("otp", ip=client_ip(request), contact=contact)
    return profile_out(await verify_contact_change(session, auth.id, contact_type, body.code))


@router.delete("/contacts/{kind}/request", response_model=ProfileOut)
async def cancel_change(
    kind: ContactKind,
    session: AsyncSession = Depends(get_session),
    auth: CurrentUser = Depends(current_user),
) -> ProfileOut:
    return profile_out(await cancel_contact_change(session, auth.id, KIND_TO_TYPE[kind]))


@router.post("/contacts/{kind}/remove", response_model=ProfileOut)
async def remove(
    kind: ContactKind,
    body: RemoveContactIn,
    request: Request,
    session: AsyncSession = Depends(get_session),
    auth: CurrentUser = Depends(current_user),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> ProfileOut:
    limiter.hit("login", ip=client_ip(request), contact=user_password_key(auth.id))
    return profile_out(
        await remove_contact(session, auth.user, KIND_TO_TYPE[kind], body.current_password)
    )
