"""Label endpoints (P6-T05: FR-027, BR-020, BR-021, NFR-010).

GET    /api/labels              the user's labels, oldest first
POST   /api/labels   {name}     create; 201
PATCH  /api/labels/{label_id}  {name}  rename
DELETE /api/labels/{label_id}  delete; 204. Linked notes lose only the link

Every endpoint needs a live session. Another user's label is 404, like a
missing one (NFR-010).
"""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.security.deps import CurrentUser, current_user
from app.services.labels import (
    LabelView,
    create_label,
    delete_label,
    list_labels,
    rename_label,
)

router = APIRouter(prefix="/labels", tags=["labels"])


class LabelNameIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str


class LabelOut(BaseModel):
    id: uuid.UUID
    name: str
    created_at: datetime
    updated_at: datetime


def label_out(view: LabelView) -> LabelOut:
    return LabelOut(
        id=view.id, name=view.name, created_at=view.created_at, updated_at=view.updated_at
    )


@router.get("")
async def labels(
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> list[LabelOut]:
    return [label_out(v) for v in await list_labels(session, user.id)]


@router.post("", status_code=201)
async def create(
    body: LabelNameIn,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> LabelOut:
    return label_out(await create_label(session, user.id, body.name))


@router.patch("/{label_id}")
async def rename(
    label_id: uuid.UUID,
    body: LabelNameIn,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> LabelOut:
    return label_out(await rename_label(session, user.id, label_id, body.name))


@router.delete("/{label_id}", status_code=204)
async def remove(
    label_id: uuid.UUID,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> Response:
    await delete_label(session, user.id, label_id)
    return Response(status_code=204)
