"""Note endpoints (P5-T01: FR-015, BR-011, BR-012, NFR-010).

POST /api/notes             create a note; 201 with ETag: "1". JSON, or multipart
                            (file, title, content_html) for a new note whose first
                            content is an image (P6-T03, design document 4.7)
GET  /api/notes             the active board: {pinned: [...], others: [...]}, no paging
GET  /api/notes/archived    the archive: {notes: [...]}, latest archived first, no paging
GET  /api/notes/{note_id}   one note, with ETag: "<version>" (design document 4.3)
PATCH /api/notes/{note_id}  If-Match: "<version>"; edit title and/or body, or the
                            whole checklist (items, P6-T01), or
                            {finalize_empty_to_trash: true} on leaving an
                            emptied note (design document 4.5)
POST /api/notes/{note_id}/pin     If-Match; top of Pinned (archived: back to ACTIVE)
POST /api/notes/{note_id}/unpin   If-Match; top of Others
POST /api/notes/{note_id}/archive   If-Match; status ARCHIVED, unpinned (FR-030)
POST /api/notes/{note_id}/unarchive If-Match; back to ACTIVE, top of Others
POST /api/notes/{note_id}/convert  If-Match; {to_type}: TEXT <-> CHECKLIST (FR-024)
POST /api/notes/{note_id}/color    If-Match; {color_code} from the palette (FR-026)
POST /api/notes/{note_id}/copy     a new note copied from this one; 201 (FR-020)
POST /api/notes/{note_id}/move    {previous_id}: right after that card, or first
                                  when null; no If-Match (FR-021)
POST   /api/notes/{note_id}/images             If-Match; multipart field "file"
GET    /api/notes/{note_id}/images/{image_id}  the image, owner only (ADR-003)
DELETE /api/notes/{note_id}/images/{image_id}  If-Match
POST /api/notes/{note_id}/versions/flush         snapshot on leaving the editor
GET  /api/notes/{note_id}/versions               history, newest first
GET  /api/notes/{note_id}/versions/{version_id}  one snapshot as a .txt file

Every endpoint needs a live session. Another user's note is 404, like a
missing one (NFR-010).
"""

import re
import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, File, Header, Request, Response, UploadFile
from fastapi.responses import Response as RawResponse
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.datastructures import UploadFile as StarletteUploadFile

from app.core.body_limit import FILE_LIMIT_BYTES
from app.core.errors import AppError
from app.db import get_session
from app.domain.notes import ColorCode, ItemIn, ItemPatch
from app.security.deps import CurrentUser, current_user
from app.services.convert import convert_note
from app.services.copy_note import copy_note
from app.services.note_images import (
    add_image,
    create_note_with_image,
    open_image,
    remove_image,
)
from app.services.notes import (
    NoteView,
    create_note,
    finalize_to_trash,
    get_note,
    list_archived,
    list_board,
    move_note,
    set_archived,
    set_color,
    set_pinned,
    update_content,
)
from app.services.versions import flush_on_exit, list_versions, version_file
from app.storage.base import StorageService, get_storage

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


class ItemPatchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Left out (or null) for a new item.
    id: uuid.UUID | None = None
    text: str
    is_checked: bool = False


class NotePatchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    # TEXT only. null removes the body; leaving the field out keeps it.
    content_html: str | None = None
    # CHECKLIST only (FR-023, A-33): the whole list in sort order, ticked items
    # included where they belong; leaving the field out keeps the list.
    items: list[ItemPatchIn] | None = Field(default=None, max_length=1000)
    # The first content save after the editor was opened (BR-016 rule 1).
    first_save_in_session: bool = False
    # Leaving the editor with empty content (design document 4.5); alone.
    finalize_empty_to_trash: bool = False


class ConvertIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    to_type: Literal["TEXT", "CHECKLIST"]


class ColorIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # BR-019: anything outside the 12 palette values is 422.
    color_code: ColorCode


class MoveIn(BaseModel):
    # The card that will come right before this one; null: first in the section.
    previous_id: uuid.UUID | None


class VersionOut(BaseModel):
    id: uuid.UUID
    note_type: str
    title: str
    created_at: datetime


class FlushOut(BaseModel):
    created: bool


class ItemOut(BaseModel):
    id: uuid.UUID
    text: str
    is_checked: bool
    # Place in the list regardless of the tick; items come in display order.
    sort_order: int


class ImageOut(BaseModel):
    id: uuid.UUID
    mime_type: str
    size_bytes: int


class LabelRefOut(BaseModel):
    id: uuid.UUID
    name: str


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
    # Set only in the trash; the client shows the days left from it (P7-T03).
    trashed_at: datetime | None
    items: list[ItemOut]
    # Display order; each is served by GET .../images/{id} (P6-T03).
    images: list[ImageOut]
    # Linked labels (FR-028, P6-T06).
    labels: list[LabelRefOut]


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
        trashed_at=view.trashed_at,
        items=[
            ItemOut(id=i.id, text=i.text, is_checked=i.is_checked, sort_order=i.sort_order)
            for i in view.items
        ],
        images=[
            ImageOut(id=i.id, mime_type=i.mime_type, size_bytes=i.size_bytes) for i in view.images
        ],
        labels=[LabelRefOut(id=label.id, name=label.name) for label in view.labels],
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


async def _read_upload(file: StarletteUploadFile) -> bytes:
    # One byte more than the limit is enough to know it is too large.
    return await file.read(FILE_LIMIT_BYTES + 1)


@router.post("", status_code=201)
async def create(
    request: Request,
    response: Response,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
    storage: StorageService = Depends(get_storage),
) -> NoteOut:
    """JSON (NoteCreateIn), or multipart with a first image (design document 4.7)."""
    content_type = request.headers.get("content-type", "")
    if content_type.startswith("multipart/form-data"):
        form = await request.form()
        file = form.get("file")
        title = form.get("title", "")
        content_html = form.get("content_html")
        if (
            not isinstance(file, StarletteUploadFile)
            or not isinstance(title, str)
            or not (content_html is None or isinstance(content_html, str))
            or set(form.keys()) - {"file", "title", "content_html"}
        ):
            raise AppError(422, "VALIDATION_ERROR")
        view = await create_note_with_image(
            session,
            storage,
            user.id,
            title=title,
            content_html=content_html,
            data=await _read_upload(file),
        )
    else:
        try:
            body = NoteCreateIn.model_validate_json(await request.body())
        except ValidationError as exc:
            raise AppError(422, "VALIDATION_ERROR") from exc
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


class ArchiveOut(BaseModel):
    notes: list[NoteOut]


# Declared before /{note_id} so "archived" is never read as a note id.
@router.get("/archived")
async def archived(
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> ArchiveOut:
    return ArchiveOut(notes=[note_out(v) for v in await list_archived(session, user.id)])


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
        if fields & {"title", "content_html", "first_save_in_session", "items"}:
            raise AppError(422, "VALIDATION_ERROR")
        view = await finalize_to_trash(session, user.id, note_id, version)
    else:
        if "items" in fields and body.items is None:
            raise AppError(422, "VALIDATION_ERROR")
        view = await update_content(
            session,
            user.id,
            note_id,
            version,
            title=body.title,
            body_given="content_html" in fields,
            content_html=body.content_html,
            first_save_in_session=body.first_save_in_session,
            items=(
                [ItemPatch(i.id, i.text, i.is_checked) for i in body.items]
                if body.items is not None
                else None
            ),
        )
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


async def _pin(
    note_id: uuid.UUID,
    pinned: bool,
    response: Response,
    user: CurrentUser,
    version: int,
    session: AsyncSession,
) -> NoteOut:
    view = await set_pinned(session, user.id, note_id, version, pinned=pinned)
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


@router.post("/{note_id}/pin")
async def pin(
    note_id: uuid.UUID,
    response: Response,
    user: CurrentUser = Depends(current_user),
    version: int = Depends(expected_version),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    return await _pin(note_id, True, response, user, version, session)


@router.post("/{note_id}/unpin")
async def unpin(
    note_id: uuid.UUID,
    response: Response,
    user: CurrentUser = Depends(current_user),
    version: int = Depends(expected_version),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    return await _pin(note_id, False, response, user, version, session)


async def _archive(
    note_id: uuid.UUID,
    archived: bool,
    response: Response,
    user: CurrentUser,
    version: int,
    session: AsyncSession,
) -> NoteOut:
    view = await set_archived(session, user.id, note_id, version, archived=archived)
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


@router.post("/{note_id}/archive")
async def archive(
    note_id: uuid.UUID,
    response: Response,
    user: CurrentUser = Depends(current_user),
    version: int = Depends(expected_version),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    return await _archive(note_id, True, response, user, version, session)


@router.post("/{note_id}/unarchive")
async def unarchive(
    note_id: uuid.UUID,
    response: Response,
    user: CurrentUser = Depends(current_user),
    version: int = Depends(expected_version),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    return await _archive(note_id, False, response, user, version, session)


@router.post("/{note_id}/color")
async def color(
    note_id: uuid.UUID,
    body: ColorIn,
    response: Response,
    user: CurrentUser = Depends(current_user),
    version: int = Depends(expected_version),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    view = await set_color(session, user.id, note_id, version, body.color_code)
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


@router.post("/{note_id}/copy", status_code=201)
async def copy(
    note_id: uuid.UUID,
    response: Response,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
    storage: StorageService = Depends(get_storage),
) -> NoteOut:
    view = await copy_note(session, storage, user.id, note_id)
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


@router.post("/{note_id}/convert")
async def convert(
    note_id: uuid.UUID,
    body: ConvertIn,
    response: Response,
    user: CurrentUser = Depends(current_user),
    version: int = Depends(expected_version),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    view = await convert_note(session, user.id, note_id, version, to_type=body.to_type)
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


@router.post("/{note_id}/move")
async def move(
    note_id: uuid.UUID,
    body: MoveIn,
    response: Response,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> NoteOut:
    view = await move_note(session, user.id, note_id, body.previous_id)
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


@router.post("/{note_id}/images")
async def upload_image(
    note_id: uuid.UUID,
    response: Response,
    file: UploadFile = File(...),
    user: CurrentUser = Depends(current_user),
    version: int = Depends(expected_version),
    session: AsyncSession = Depends(get_session),
    storage: StorageService = Depends(get_storage),
) -> NoteOut:
    view = await add_image(session, storage, user.id, note_id, version, await _read_upload(file))
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


@router.get("/{note_id}/images/{image_id}")
async def image(
    note_id: uuid.UUID,
    image_id: uuid.UUID,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
    storage: StorageService = Depends(get_storage),
) -> StreamingResponse:
    stream, media_type = await open_image(session, storage, user.id, note_id, image_id)
    return StreamingResponse(
        stream,
        media_type=media_type,
        headers={
            # An image never changes under its id; only this browser keeps it.
            "Cache-Control": "private, max-age=86400",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "inline",
        },
    )


@router.delete("/{note_id}/images/{image_id}")
async def delete_image(
    note_id: uuid.UUID,
    image_id: uuid.UUID,
    response: Response,
    user: CurrentUser = Depends(current_user),
    version: int = Depends(expected_version),
    session: AsyncSession = Depends(get_session),
    storage: StorageService = Depends(get_storage),
) -> NoteOut:
    view = await remove_image(session, storage, user.id, note_id, image_id, version)
    response.headers["ETag"] = etag(view.version)
    return note_out(view)


@router.post("/{note_id}/versions/flush")
async def flush(
    note_id: uuid.UUID,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> FlushOut:
    return FlushOut(created=await flush_on_exit(session, user.id, note_id))


@router.get("/{note_id}/versions")
async def versions(
    note_id: uuid.UUID,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> list[VersionOut]:
    entries = await list_versions(session, user.id, note_id)
    return [
        VersionOut(id=e.id, note_type=e.note_type, title=e.title, created_at=e.created_at)
        for e in entries
    ]


@router.get("/{note_id}/versions/{version_id}")
async def download_version(
    note_id: uuid.UUID,
    version_id: uuid.UUID,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> RawResponse:
    file = await version_file(session, user.id, note_id, version_id)
    return RawResponse(
        content=file.body,
        media_type="text/plain; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{file.filename}"',
            "Cache-Control": "private, no-store",
        },
    )
