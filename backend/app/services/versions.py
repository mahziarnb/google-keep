"""Version snapshots taken while a note is saved (BR-016, FR-022; design document 4.4).

Only the snapshot rules that belong to a content save live here (P5-T02):

1. The first content save of an editing session (the client sends
   first_save_in_session) snapshots the state *before* the change.
2. Any content save at least five minutes after the last snapshot (or when
   the note has none yet) does the same. The server decides; the client has
   no timer.

A snapshot is only inserted when (note_type, title, plain content) differs
from the note's last snapshot, and after an insert only the newest 30 are
kept. Everything runs in the caller's transaction, under notes FOR UPDATE.
Formatting, colour, images and status changes never snapshot (SRS 4.6).
"""

import uuid
from typing import Any

from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Note, NoteVersion

MAX_VERSIONS = 30
INTERVAL = text("interval '5 minutes'")


def snapshot_content(note: Note, items: list[tuple[str, bool]]) -> dict[str, Any]:
    """Design document 2.7: {"text": ...} or {"items": [...]} in display order."""
    if note.note_type == "CHECKLIST":
        return {"items": [{"text": t, "is_checked": c} for t, c in items]}
    return {"text": note.content_plain_text or ""}


async def snapshot_before_save(
    session: AsyncSession,
    note: Note,
    items: list[tuple[str, bool]],
    *,
    first_save_in_session: bool,
) -> bool:
    """Apply rules 1 and 2 to the note's current (pre-change) state.

    Returns True when a row was inserted.
    """
    last = (
        await session.execute(
            select(
                NoteVersion.note_type_snapshot,
                NoteVersion.title_snapshot,
                NoteVersion.content_plain_snapshot,
                (NoteVersion.created_at <= func.now() - INTERVAL).label("is_old"),
            )
            .where(NoteVersion.note_id == note.id)
            .order_by(NoteVersion.created_at.desc(), NoteVersion.id.desc())
            .limit(1)
        )
    ).one_or_none()
    if not first_save_in_session and last is not None and not last.is_old:
        return False
    content = snapshot_content(note, items)
    if last is not None and (
        last.note_type_snapshot,
        last.title_snapshot,
        last.content_plain_snapshot,
    ) == (note.note_type, note.title, content):
        return False
    session.add(
        NoteVersion(
            note_id=note.id,
            note_type_snapshot=note.note_type,
            title_snapshot=note.title,
            content_plain_snapshot=content,
        )
    )
    await session.flush()
    await _keep_newest(session, note.id)
    return True


async def _keep_newest(session: AsyncSession, note_id: uuid.UUID) -> None:
    """BR-016: at most 30 snapshots per note; the oldest go first."""
    newest = (
        select(NoteVersion.id)
        .where(NoteVersion.note_id == note_id)
        .order_by(NoteVersion.created_at.desc(), NoteVersion.id.desc())
        .limit(MAX_VERSIONS)
    )
    await session.execute(
        delete(NoteVersion).where(NoteVersion.note_id == note_id, NoteVersion.id.not_in(newest))
    )
