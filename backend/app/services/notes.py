"""Notes: create, read and the board list (P5-T01: FR-015, BR-011, BR-012, NFR-010).

* Isolation (NFR-010, design document 2.1): every query filters on
  notes.user_id = current user. Another user's note is answered exactly like
  a missing one, 404 NOTE_NOT_FOUND, so ids cannot be probed.
* Creating a note takes the board mutex first (design document 4.1, item 1)
  and puts the card on top of Others: version 1, colour DEFAULT, not pinned
  (FR-015 step 3).
* A new note without valid content is never stored (BR-011): 422 NOTE_EMPTY.
  The client does not even send it (FR-015); the check is the server's guard.
* Rich text is cleaned before anything is checked or stored (P5-T03); the
  20,000-character limit counts the visible text only (BR-012).
"""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.domain.notes import (
    ItemIn,
    NoteType,
    check_body_length,
    has_valid_content,
    note_empty,
    validate_items,
    validate_title,
)
from app.domain.rich_text import clean_body
from app.models import Note, NoteChecklistItem
from app.services.board import lock_board, top_of_section


@dataclass(frozen=True)
class ItemView:
    id: uuid.UUID
    text: str
    is_checked: bool


@dataclass(frozen=True)
class NoteView:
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
    # Display order: unchecked first, then checked, each by sort_order.
    items: list[ItemView]


@dataclass(frozen=True)
class Board:
    pinned: list[NoteView]
    others: list[NoteView]


def note_not_found() -> AppError:
    return AppError(404, "NOTE_NOT_FOUND")


async def _items_by_note(
    session: AsyncSession, note_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[ItemView]]:
    if not note_ids:
        return {}
    rows = await session.execute(
        select(
            NoteChecklistItem.note_id,
            NoteChecklistItem.id,
            NoteChecklistItem.text,
            NoteChecklistItem.is_checked,
        )
        .where(NoteChecklistItem.note_id.in_(note_ids))
        .order_by(
            NoteChecklistItem.note_id,
            NoteChecklistItem.is_checked.asc(),
            NoteChecklistItem.sort_order.asc(),
        )
    )
    result: dict[uuid.UUID, list[ItemView]] = {}
    for r in rows:
        result.setdefault(r.note_id, []).append(ItemView(r.id, r.text, r.is_checked))
    return result


def _view(note: Note, items: list[ItemView]) -> NoteView:
    return NoteView(
        id=note.id,
        note_type=note.note_type,
        title=note.title,
        content_html=note.content_html,
        color_code=note.color_code,
        is_pinned=note.is_pinned,
        status=note.status,
        version=note.version,
        created_at=note.created_at,
        updated_at=note.updated_at,
        items=items,
    )


async def create_note(
    session: AsyncSession,
    user_id: uuid.UUID,
    *,
    note_type: NoteType,
    title: str,
    content_html: str | None,
    items: list[ItemIn],
) -> NoteView:
    """FR-015: a TEXT note (title and/or body) or a CHECKLIST note (title and/or items).

    A note never has both a body and items (chk_notes_checklist_no_body), so
    sending both is 422 BODY_AND_ITEMS.
    """
    clean_title = validate_title(title)
    if note_type == "TEXT":
        if items:
            raise AppError(422, "BODY_AND_ITEMS")
        body = clean_body(content_html)
        if body is not None:
            check_body_length(body[1])
        clean_items: list[ItemIn] = []
    else:
        if content_html is not None and clean_body(content_html) is not None:
            raise AppError(422, "BODY_AND_ITEMS")
        body = None
        clean_items = validate_items(items)
    if not has_valid_content(clean_title, body[1] if body else None, clean_items):
        raise note_empty()

    async with transaction(session):
        await lock_board(session, user_id)
        note = Note(
            user_id=user_id,
            note_type=note_type,
            title=clean_title,
            content_html=body[0] if body else None,
            content_plain_text=body[1] if body else None,
            sort_order=await top_of_section(session, user_id, "OTHERS"),
        )
        session.add(note)
        await session.flush()
        session.add_all(
            NoteChecklistItem(note_id=note.id, text=i.text, is_checked=i.is_checked, sort_order=n)
            for n, i in enumerate(clean_items)
        )
        await session.flush()
        await session.refresh(note)
        return _view(note, (await _items_by_note(session, [note.id])).get(note.id, []))


async def get_note(session: AsyncSession, user_id: uuid.UUID, note_id: uuid.UUID) -> NoteView:
    """One of the user's notes, in any status (a trashed note can still be viewed)."""
    async with transaction(session):
        note = (
            await session.execute(
                select(Note)
                .where(Note.id == note_id, Note.user_id == user_id)
                .execution_options(populate_existing=True)
            )
        ).scalar_one_or_none()
        if note is None:
            raise note_not_found()
        return _view(note, (await _items_by_note(session, [note.id])).get(note.id, []))


async def list_board(session: AsyncSession, user_id: uuid.UUID) -> Board:
    """The active board, without paging: Pinned and Others, each in display order.

    Order (design document 4.2, idx_notes_active_board): sort_order, then
    created_at, then id, all descending.
    """
    async with transaction(session):
        notes = (
            (
                await session.execute(
                    select(Note)
                    .where(Note.user_id == user_id, Note.status == "ACTIVE")
                    .order_by(
                        Note.is_pinned.desc(),
                        Note.sort_order.desc(),
                        Note.created_at.desc(),
                        Note.id.desc(),
                    )
                    .execution_options(populate_existing=True)
                )
            )
            .scalars()
            .all()
        )
        items = await _items_by_note(session, [n.id for n in notes])
    views = [_view(n, items.get(n.id, [])) for n in notes]
    return Board(
        pinned=[v for v in views if v.is_pinned],
        others=[v for v in views if not v.is_pinned],
    )
