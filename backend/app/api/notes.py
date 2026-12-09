"""Note endpoints (P5-T01: FR-015, BR-011, BR-012, NFR-010).

POST /api/notes             create a note; 201 with ETag: "1"
GET  /api/notes             the active board: {pinned: [...], others: [...]}, no paging
GET  /api/notes/{note_id}   one note, with ETag: "<version>" (design document 4.3)

Every endpoint needs a live session. Another user's note is 404, like a
missing one (NFR-010).
"""

import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.domain.notes import ItemIn
from app.security.deps import CurrentUser, current_user
from app.services.notes import NoteView, create_note, get_note, list_board

router = APIRouter(prefix="/notes", tags=["notes"])


class ItemCreateIn(BaseModel):
    text: str
    is_checked: bool = False


class NoteCreateIn(BaseModel):
    note_type: Literal["TEXT", "CHECKLIST"] = "TEXT"
    title: str = ""
    # TEXT only: HTML from the editor; cleaned on the server (P5-T03).
    content_html: str | None = None
    # CHECKLIST only, in display order; empty items are dropped (BR-011).
    items: list[ItemCreateIn] = Field(default_factory=list)


class ItemOut(BaseModel):
    id: uuid.UUID
    text: str
    is_checked: bool


class NoteOut(BaseModel):
    id: uuid.UUID
    note_type: str
    title: str
    content_html: str | None
    color_code: str
    is_pinned: bool
    status: str
    version: int
    created_at: datetime
    updated_at: datetime
    items: list[ItemOut]


class BoardOut(BaseModel):
    pinned: list[NoteOut]
    others: list[NoteOut]


def note_out(view: NoteView) -> NoteOut:
    return NoteOut(
        id=view.id,
        note_type=view.note_type,
        title=view.title,
        content_html=view.content_html,
        color_code=view.color_code,
        is_pinned=view.is_pinned,
        status=view.status,
        version=view.version,
        created_at=view.created_at,
        updated_at=view.updated_at,
        items=[ItemOut(id=i.id, text=i.text, is_checked=i.is_checked) for i in view.items],
    )


def etag(version: int) -> str:
    """The note's version as a strong ETag (design document 4.3)."""
    return f'"{version}"'


@router.post("", status_code=201)
async def create(
    body: NoteCreateIn,
    response: Response,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    view = await create_note(
        session,
        user.id,
        note_type=body.note_type,
        title=body.title,
        content_html=body.content_html,
        items=[ItemIn(i.text, i.is_checked) for i in body.items],
    )
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


@router.get("")
async def board(
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> BoardOut:
    result = await list_board(session, user.id)
    return BoardOut(
        pinned=[note_out(v) for v in result.pinned],
        others=[note_out(v) for v in result.others],
    )


@router.get("/{note_id}")
async def read(
    note_id: uuid.UUID,
    response: Response,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    view = await get_note(session, user.id, note_id)
    response.headers["ETag"] = etag(view.version)
    return note_out(view)
