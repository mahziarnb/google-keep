r"""Search and filter (P7-T01: FR-029, BR-022, BR-023, NFR-010).

* Text (BR-022): Partial Match on the title, the plain body text and the
  checklist items, with the database function normalize_persian_search on
  both sides (Arabic ي/ك -> ی/ک, English lowercase; design document 2.5),
  so the GIN pg_trgm indexes can serve the query. The wildcard characters
  of the query (% _ \) are escaped and match literally.
* Link filter: http://, https:// or www. (any letter case) in the title, the
  plain body text or an item. The match is on plain text, never on HTML.
* Combination (BR-023): different categories (text, type, label, colour)
  are ANDed; several values of one category are ORed.
* Only ACTIVE and ARCHIVED notes are searched; a trashed note never shows
  up (FR-029). Results are ordered by updated_at, then id, both descending.
* Every query filters on notes.user_id (NFR-010). A label id of another
  user matches nothing.
"""

import uuid
from collections.abc import Sequence
from typing import Any, Literal

from sqlalchemy import ColumnElement, and_, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import transaction
from app.domain.notes import ColorCode
from app.models import Label, Note, NoteChecklistItem, NoteImage, NoteLabel
from app.services.notes import NoteView, note_views

ContentType = Literal["CHECKLIST", "IMAGE", "LINK"]

# BR-022: a URL starts with http://, https:// or www. (case-insensitive).
LINK_PATTERN = r"(https?://|www\.)"


def escape_like(text: str) -> str:
    """Make %, _ and the escape character match themselves in LIKE."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _norm(column: Any) -> ColumnElement[str]:
    return func.normalize_persian_search(column)


def _text_match(query: str) -> ColumnElement[bool]:
    pattern = "%" + escape_like(query) + "%"
    needle = func.normalize_persian_search(pattern)
    item_hit = exists().where(
        NoteChecklistItem.note_id == Note.id,
        _norm(NoteChecklistItem.text).like(needle, escape="\\"),
    )
    return or_(
        _norm(Note.title).like(needle, escape="\\"),
        _norm(Note.content_plain_text).like(needle, escape="\\"),
        item_hit,
    )


def _has_link() -> ColumnElement[bool]:
    item_link = exists().where(
        NoteChecklistItem.note_id == Note.id,
        NoteChecklistItem.text.op("~*")(LINK_PATTERN),
    )
    return or_(
        Note.title.op("~*")(LINK_PATTERN),
        Note.content_plain_text.op("~*")(LINK_PATTERN),
        item_link,
    )


def _type_match(types: Sequence[ContentType]) -> ColumnElement[bool]:
    parts: list[ColumnElement[bool]] = []
    if "CHECKLIST" in types:
        parts.append(Note.note_type == "CHECKLIST")
    if "IMAGE" in types:
        parts.append(exists().where(NoteImage.note_id == Note.id))
    if "LINK" in types:
        parts.append(_has_link())
    return or_(*parts)


def _label_match(user_id: uuid.UUID, label_ids: Sequence[uuid.UUID]) -> ColumnElement[bool]:
    return exists().where(
        NoteLabel.note_id == Note.id,
        NoteLabel.label_id.in_(label_ids),
        NoteLabel.label_id == Label.id,
        Label.user_id == user_id,
    )


async def search_notes(
    session: AsyncSession,
    user_id: uuid.UUID,
    *,
    query: str,
    types: Sequence[ContentType],
    label_ids: Sequence[uuid.UUID],
    colors: Sequence[ColorCode],
) -> list[NoteView]:
    """FR-029: the matching notes, newest edit first. No paging (decision of 2026-12-10)."""
    conditions: list[ColumnElement[bool]] = [
        Note.user_id == user_id,
        Note.status.in_(("ACTIVE", "ARCHIVED")),
    ]
    text = query.strip()
    if text:
        conditions.append(_text_match(text))
    if types:
        conditions.append(_type_match(types))
    if label_ids:
        conditions.append(_label_match(user_id, label_ids))
    if colors:
        conditions.append(Note.color_code.in_(colors))
    async with transaction(session):
        notes = list(
            (
                await session.execute(
                    select(Note)
                    .where(and_(*conditions))
                    .order_by(Note.updated_at.desc(), Note.id.desc())
                    .execution_options(populate_existing=True)
                )
            )
            .scalars()
            .all()
        )
        return await note_views(session, notes)
