"""Trash (P7-T03: FR-031, BR-024, BR-025, UC-006, NFR-010; decision A-41).

POST   /api/notes/{note_id}/trash    If-Match; to the trash, unpinned
POST   /api/notes/{note_id}/restore  If-Match; back to the previous status, on
                                     top of its section; 410 NOTE_EXPIRED after 7 days
DELETE /api/notes/{note_id}          a trashed note, forever; 204. No If-Match.
                                     A note outside the trash: 409 NOTE_NOT_TRASHED
GET    /api/trash                    {notes: [...]}, latest trashed first, no paging
DELETE /api/trash                    empty the trash: {deleted: <count>}

Every endpoint needs a live session. Another user's note is 404.
"""

import uuid

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.notes import NoteOut, etag, expected_version, note_out
from app.db import get_session
from app.security.deps import CurrentUser, current_user
from app.services.trash import delete_forever, empty_trash, list_trash, move_to_trash, restore
from app.storage.base import StorageService, get_storage

router = APIRouter(tags=["trash"])


class TrashOut(BaseModel):
    notes: list[NoteOut]


class EmptiedOut(BaseModel):
    deleted: int


@router.post("/notes/{note_id}/trash")
async def trash_note(
    note_id: uuid.UUID,
    response: Response,
    user: CurrentUser = Depends(current_user),
    version: int = Depends(expected_version),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    view = await move_to_trash(session, user.id, note_id, version)
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


@router.post("/notes/{note_id}/restore")
async def restore_note(
    note_id: uuid.UUID,
    response: Response,
    user: CurrentUser = Depends(current_user),
    version: int = Depends(expected_version),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    view = await restore(session, user.id, note_id, version)
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


@router.delete("/notes/{note_id}", status_code=204)
async def delete_note(
    note_id: uuid.UUID,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
    storage: StorageService = Depends(get_storage),
) -> Response:
    await delete_forever(session, storage, user.id, note_id)
    return Response(status_code=204)


@router.get("/trash")
async def trash(
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> TrashOut:
    return TrashOut(notes=[note_out(v) for v in await list_trash(session, user.id)])


@router.delete("/trash")
async def empty(
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
    storage: StorageService = Depends(get_storage),
) -> EmptiedOut:
    return EmptiedOut(deleted=await empty_trash(session, storage, user.id))
