"""Note endpoints (P5-T01: FR-015, BR-011, BR-012, NFR-010).

POST /api/notes             create a note; 201 with ETag: "1"
GET  /api/notes             the active board: {pinned: [...], others: [...]}, no paging
GET  /api/notes/{note_id}   one note, with ETag: "<version>" (design document 4.3)
PATCH /api/notes/{note_id}  If-Match: "<version>"; edit title and/or body, or
                            {finalize_empty_to_trash: true} on leaving an
                            emptied note (design document 4.5)

Every endpoint needs a live session. Another user's note is 404, like a
missing one (NFR-010).
"""

import re
import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Header, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import get_session
from app.domain.notes import ItemIn
from app.security.deps import CurrentUser, current_user
from app.services.notes import (
    NoteView,
    create_note,
    finalize_to_trash,
    get_note,
    list_board,
    update_content,
)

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


class NotePatchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    # TEXT only. null removes the body; leaving the field out keeps it.
    content_html: str | None = None
    # The first content save after the editor was opened (BR-016 rule 1).
    first_save_in_session: bool = False
    # Leaving the editor with empty content (design document 4.5); alone.
    finalize_empty_to_trash: bool = False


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


_IF_MATCH = re.compile(r'^"?([1-9][0-9]{0,9})"?$')


def expected_version(if_match: str | None = Header(default=None, alias="If-Match")) -> int:
    """The version the client edited (design document 4.3).

    Missing: 428 PRECONDITION_REQUIRED. Not a positive number ("*", a list,
    text): 400 INVALID_IF_MATCH_HEADER.
    """
    if if_match is None:
        raise AppError(428, "PRECONDITION_REQUIRED")
    match = _IF_MATCH.match(if_match.strip())
    if match is None or int(match.group(1)) > 2_147_483_647:
        raise AppError(400, "INVALID_IF_MATCH_HEADER")
    return int(match.group(1))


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


@router.patch("/{note_id}")
async def edit(
    note_id: uuid.UUID,
    body: NotePatchIn,
    response: Response,
    user: CurrentUser = Depends(current_user),
    version: int = Depends(expected_version),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    fields = body.model_fields_set
    if body.finalize_empty_to_trash:
        if fields & {"title", "content_html", "first_save_in_session"}:
            raise AppError(422, "VALIDATION_ERROR")
        view = await finalize_to_trash(session, user.id, note_id, version)
    else:
        view = await update_content(
            session,
            user.id,
            note_id,
            version,
            title=body.title,
            body_given="content_html" in fields,
            content_html=body.content_html,
            first_save_in_session=body.first_save_in_session,
        )
    response.headers["ETag"] = etag(view.version)
    return note_out(view)
