"""Profile picture endpoints (P4-T04: FR-014, BR-010, NFR-005, NFR-010).

POST   /api/profile/avatar   multipart field "file": a square JPEG or PNG
                             cropped by the client; answers with the profile
GET    /api/profile/avatar   the signed-in user's own picture
DELETE /api/profile/avatar   remove the picture (204, also when none exists)

There is no user id in these paths: a user can only ever reach their own
file (NFR-010). Files are never served by Caddy from the volume (ADR-003).
"""

from fastapi import APIRouter, Depends, File, Response, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.profile import ProfileOut, profile_out
from app.core.body_limit import FILE_LIMIT_BYTES
from app.db import get_session
from app.security.deps import CurrentUser, current_user
from app.services.avatar import open_avatar, remove_avatar, upload_avatar
from app.services.profile import get_profile
from app.storage.base import StorageService, get_storage

router = APIRouter(prefix="/profile/avatar", tags=["profile"])


@router.post("", response_model=ProfileOut)
async def upload(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
    storage: StorageService = Depends(get_storage),
    auth: CurrentUser = Depends(current_user),
) -> ProfileOut:
    # One byte more than the limit is enough to know it is too large.
    data = await file.read(FILE_LIMIT_BYTES + 1)
    await upload_avatar(session, storage, auth.id, data)
    return profile_out(await get_profile(session, auth.id))


@router.get("")
async def download(
    session: AsyncSession = Depends(get_session),
    storage: StorageService = Depends(get_storage),
    auth: CurrentUser = Depends(current_user),
) -> StreamingResponse:
    stream, media_type = await open_avatar(session, storage, auth.id)
    return StreamingResponse(
        stream,
        media_type=media_type,
        headers={
            # Personal data: only this browser may keep it, and must ask again.
            "Cache-Control": "private, no-cache",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "inline",
        },
    )


@router.delete("", status_code=204)
async def delete(
    session: AsyncSession = Depends(get_session),
    storage: StorageService = Depends(get_storage),
    auth: CurrentUser = Depends(current_user),
) -> Response:
    await remove_avatar(session, storage, auth.id)
    return Response(status_code=204)
