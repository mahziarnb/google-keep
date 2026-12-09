"""Labels on notes and the label view (P6-T06: FR-028, BR-021, BR-023, NFR-010).

PUT    /api/notes/{note_id}/labels/{label_id}  link the label; the note
DELETE /api/notes/{note_id}/labels/{label_id}  unlink it; the note
GET    /api/labels/{label_id}/notes            {pinned, others, archived}

Linking needs no If-Match: it is independent of the version (SRS 4.6), so
the ETag in the answer is the note's unchanged version. Every endpoint
needs a live session; another user's note or label is 404.
"""

import uuid

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.notes import NoteOut, etag, note_out
from app.db import get_session
from app.security.deps import CurrentUser, current_user
from app.services.note_labels import list_label_notes, set_label

router = APIRouter(tags=["labels"])


class LabelNotesOut(BaseModel):
    pinned: list[NoteOut]
    others: list[NoteOut]
    archived: list[NoteOut]


async def _set(
    note_id: uuid.UUID,
    label_id: uuid.UUID,
    linked: bool,
    response: Response,
    user: CurrentUser,
    session: AsyncSession,
) -> NoteOut:
    view = await set_label(session, user.id, note_id, label_id, linked=linked)
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


@router.put("/notes/{note_id}/labels/{label_id}")
async def link(
    note_id: uuid.UUID,
    label_id: uuid.UUID,
    response: Response,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    return await _set(note_id, label_id, True, response, user, session)


@router.delete("/notes/{note_id}/labels/{label_id}")
async def unlink(
    note_id: uuid.UUID,
    label_id: uuid.UUID,
    response: Response,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    return await _set(note_id, label_id, False, response, user, session)


@router.get("/labels/{label_id}/notes")
async def label_notes(
    label_id: uuid.UUID,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> LabelNotesOut:
    result = await list_label_notes(session, user.id, label_id)
    return LabelNotesOut(
        pinned=[note_out(v) for v in result.pinned],
        others=[note_out(v) for v in result.others],
        archived=[note_out(v) for v in result.archived],
    )
