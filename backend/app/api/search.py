"""Search and filter (P7-T01: FR-029, BR-022, BR-023, NFR-010).

GET /api/search   {notes: [...]}, active and archived notes, newest edit first
    q         text, Partial Match on title, body and checklist items (max 200)
    type      CHECKLIST | IMAGE | LINK, repeatable (values ORed)
    label_id  a label id, repeatable (values ORed)
    color     a palette colour, repeatable (values ORed)

Different parameters are ANDed. With no parameter every active and archived
note is returned. A trashed note never appears. Needs a live session.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.notes import NoteOut, note_out
from app.db import get_session
from app.domain.notes import ColorCode
from app.security.deps import CurrentUser, current_user
from app.services.search import ContentType, search_notes

router = APIRouter(tags=["search"])


class SearchOut(BaseModel):
    notes: list[NoteOut]


@router.get("/search")
async def search(
    q: Annotated[str, Query(max_length=200)] = "",
    type: Annotated[list[ContentType] | None, Query()] = None,
    label_id: Annotated[list[uuid.UUID] | None, Query()] = None,
    color: Annotated[list[ColorCode] | None, Query()] = None,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> SearchOut:
    views = await search_notes(
        session,
        user.id,
        query=q,
        types=type or [],
        label_ids=label_id or [],
        colors=color or [],
    )
    return SearchOut(notes=[note_out(v) for v in views])
