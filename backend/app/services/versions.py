"""Version history (P5-T02, P5-T04: FR-022, BR-016, UC-006; design document 4.4).

Snapshots taken during a content save (P5-T02):

1. The first content save of an editing session (the client sends
   first_save_in_session) snapshots the state *before* the change.
2. Any content save at least five minutes after the last snapshot (or when
   the note has none yet) does the same. The server decides; the client has
   no timer.

A snapshot is only inserted when (note_type, title, plain content) differs
from the note's last snapshot, and after an insert only the newest 30 are
kept. Everything runs in the caller's transaction, under notes FOR UPDATE.
Formatting, colour, images and status changes never snapshot (SRS 4.6).

P5-T04 adds rule 3, the snapshot on leaving the editor normally (flush),
and reading: the list of a note's snapshots and one snapshot as a .txt
file (design document 2.7). Reading never changes the note (FR-022).
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.models import Note, NoteChecklistItem, NoteVersion

MAX_VERSIONS = 30
INTERVAL = text("interval '5 minutes'")


def snapshot_content(note: Note, items: list[tuple[str, bool]]) -> dict[str, Any]:
    """Design document 2.7: {"text": ...} or {"items": [...]} in display order."""
    if note.note_type == "CHECKLIST":
        return {"items": [{"text": t, "is_checked": c} for t, c in items]}
    return {"text": note.content_plain_text or ""}


async def _last(session: AsyncSession, note_id: uuid.UUID) -> Any:
    return (
        await session.execute(
            select(
                NoteVersion.note_type_snapshot,
                NoteVersion.title_snapshot,
                NoteVersion.content_plain_snapshot,
                (NoteVersion.created_at <= func.now() - INTERVAL).label("is_old"),
            )
            .where(NoteVersion.note_id == note_id)
            .order_by(NoteVersion.created_at.desc(), NoteVersion.id.desc())
            .limit(1)
        )
    ).one_or_none()


async def _insert_unless_same(
    session: AsyncSession, note: Note, items: list[tuple[str, bool]], last: Any
) -> bool:
    """No consecutive duplicates (BR-016), then keep only the newest 30."""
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
    last = await _last(session, note.id)
    if not first_save_in_session and last is not None and not last.is_old:
        return False
    return await _insert_unless_same(session, note, items, last)


async def snapshot_now(session: AsyncSession, note: Note, items: list[tuple[str, bool]]) -> bool:
    """The note's current state, unless it equals the last snapshot (FR-024, A-34).

    Converting the note type always records the state before the change,
    so the text and ticks the conversion drops can still be downloaded.
    """
    return await _insert_unless_same(session, note, items, await _last(session, note.id))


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


# --- P5-T04: flush, list and download ---------------------------------------


@dataclass(frozen=True)
class VersionEntry:
    id: uuid.UUID
    note_type: str
    title: str
    created_at: datetime


@dataclass(frozen=True)
class VersionFile:
    filename: str
    body: bytes


def _not_found() -> AppError:
    return AppError(404, "NOTE_NOT_FOUND")


async def _own_note(
    session: AsyncSession, user_id: uuid.UUID, note_id: uuid.UUID, *, lock: bool
) -> Note:
    query = (
        select(Note)
        .where(Note.id == note_id, Note.user_id == user_id)
        .execution_options(populate_existing=True)
    )
    note = (await session.execute(query.with_for_update() if lock else query)).scalar_one_or_none()
    if note is None:
        raise _not_found()
    return note


async def _display_items(session: AsyncSession, note_id: uuid.UUID) -> list[tuple[str, bool]]:
    rows = await session.execute(
        select(NoteChecklistItem.text, NoteChecklistItem.is_checked)
        .where(NoteChecklistItem.note_id == note_id)
        .order_by(NoteChecklistItem.is_checked.asc(), NoteChecklistItem.sort_order.asc())
    )
    return [(r.text, r.is_checked) for r in rows]


async def flush_on_exit(session: AsyncSession, user_id: uuid.UUID, note_id: uuid.UUID) -> bool:
    """Rule 3: leaving the editor normally snapshots the current state.

    Only when it differs from the last snapshot. No If-Match, no version or
    updated_at change (SRS 4.6). A trashed note is read-only (FR-031).
    """
    async with transaction(session):
        note = await _own_note(session, user_id, note_id, lock=True)
        if note.status == "TRASHED":
            raise AppError(409, "NOTE_IS_TRASHED")
        items = await _display_items(session, note.id)
        return await _insert_unless_same(session, note, items, await _last(session, note.id))


async def list_versions(
    session: AsyncSession, user_id: uuid.UUID, note_id: uuid.UUID
) -> list[VersionEntry]:
    """FR-022 step 3: newest first, with the time each was taken."""
    async with transaction(session):
        await _own_note(session, user_id, note_id, lock=False)
        rows = await session.execute(
            select(
                NoteVersion.id,
                NoteVersion.note_type_snapshot,
                NoteVersion.title_snapshot,
                NoteVersion.created_at,
            )
            .where(NoteVersion.note_id == note_id)
            .order_by(NoteVersion.created_at.desc(), NoteVersion.id.desc())
        )
        return [VersionEntry(r[0], r[1], r[2], r[3]) for r in rows]


def version_text(title: str, content: dict[str, Any]) -> bytes:
    """Design document 2.7: title and a blank line, then the text or one item a line.

    UTF-8 with BOM and CRLF line ends, so Windows Notepad shows Persian right.
    """
    lines: list[str] = [title, ""] if title else []
    if "items" in content:
        lines += [("[x] " if i["is_checked"] else "[ ] ") + i["text"] for i in content["items"]]
    else:
        lines += str(content.get("text", "")).split("\n")
    return "\ufeff".encode() + "\r\n".join(lines).encode("utf-8")


async def version_file(
    session: AsyncSession, user_id: uuid.UUID, note_id: uuid.UUID, version_id: uuid.UUID
) -> VersionFile:
    """One snapshot as a .txt file (UC-006 step 4); the note is not touched."""
    async with transaction(session):
        await _own_note(session, user_id, note_id, lock=False)
        row = (
            await session.execute(
                select(
                    NoteVersion.title_snapshot,
                    NoteVersion.content_plain_snapshot,
                    NoteVersion.created_at,
                ).where(NoteVersion.id == version_id, NoteVersion.note_id == note_id)
            )
        ).one_or_none()
        if row is None:
            raise AppError(404, "VERSION_NOT_FOUND")
    stamp = row.created_at.strftime("%Y%m%d-%H%M%S")
    return VersionFile(f"note-version-{stamp}.txt", version_text(row[0], row[1]))
