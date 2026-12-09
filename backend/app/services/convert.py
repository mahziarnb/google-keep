"""Converting a note between TEXT and CHECKLIST (P6-T02: FR-024, BR-017, BR-013, UC-005).

Design document 2.8:

* TEXT -> CHECKLIST: the visible text (formatting dropped) is split on
  newlines; every line that is not empty after trimming becomes an unticked
  item, in order (sort_order 0, 1, 2, ...). More than 200 items or an item
  over 500 characters is 422 and nothing changes. The body columns become
  NULL.
* CHECKLIST -> TEXT: the items in display order (unticked first, then
  ticked; each by sort_order) are joined with newlines, without ticks. Over
  20,000 characters is 422 CONTENT_TOO_LONG. Each line becomes one
  paragraph; the items are deleted in the same transaction.

Title and images stay. The conversion checks If-Match, adds 1 to the
version, touches updated_at (SRS 4.6) and records the state before the
change in the history, unless it equals the last snapshot (A-34). Asking
for the type the note already has changes nothing. A trashed note is
read-only (FR-031).
"""

import html
import uuid

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import transaction
from app.domain.notes import ItemIn, NoteType, check_body_length, validate_items
from app.models import NoteChecklistItem
from app.services.notes import (
    NoteView,
    _bump,
    _check_writable,
    _items_by_note,
    _lock_note,
    note_view,
)
from app.services.versions import snapshot_now


def text_to_items(plain_text: str | None) -> list[ItemIn]:
    """Non-empty trimmed lines, in order, all unticked; BR-017 limits apply."""
    lines = (plain_text or "").split("\n")
    return validate_items([ItemIn(line) for line in lines])


def items_to_body(items: list[tuple[str, bool]]) -> tuple[str, str] | None:
    """(content_html, content_plain_text) from items in display order; None if none."""
    if not items:
        return None
    plain = "\n".join(t for t, _ in items)
    check_body_length(plain)
    return "".join(f"<p>{html.escape(t, quote=False)}</p>" for t, _ in items), plain


async def convert_note(
    session: AsyncSession,
    user_id: uuid.UUID,
    note_id: uuid.UUID,
    expected_version: int,
    *,
    to_type: NoteType,
) -> NoteView:
    async with transaction(session):
        note = await _lock_note(session, user_id, note_id)
        _check_writable(note, expected_version)
        rows = (await _items_by_note(session, [note.id])).get(note.id, [])
        if note.note_type == to_type:
            return await note_view(session, note, rows)
        shown = [(r.text, r.is_checked) for r in rows]  # display order

        if to_type == "CHECKLIST":
            new_items = text_to_items(note.content_plain_text)
            values: dict[str, object] = {
                "note_type": "CHECKLIST",
                "content_html": None,
                "content_plain_text": None,
            }
        else:
            body = items_to_body(shown)
            values = {
                "note_type": "TEXT",
                "content_html": body[0] if body else None,
                "content_plain_text": body[1] if body else None,
            }

        await snapshot_now(session, note, shown)
        updated = await _bump(session, note, expected_version, values, touch_updated_at=True)
        if to_type == "CHECKLIST":
            session.add_all(
                NoteChecklistItem(note_id=note.id, text=i.text, is_checked=False, sort_order=n)
                for n, i in enumerate(new_items)
            )
        else:
            await session.execute(
                delete(NoteChecklistItem).where(NoteChecklistItem.note_id == note.id)
            )
        await session.flush()
        return await note_view(session, updated)
