"""Notes: create, read, list and edit (P5-T01, P5-T02: FR-015, FR-017, BR-011 to
BR-013, BR-023, NFR-007, NFR-010).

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

Editing (P5-T02, design document 4.3 and 4.5):

* The note row is locked (FOR UPDATE) and the expected version from If-Match
  is compared; the UPDATE itself also carries "AND version = :expected", so
  compare and increment are one atomic statement (NFR-007). A mismatch is
  409 VERSION_CONFLICT with the current version.
* A trashed note is read-only: 409 NOTE_IS_TRASHED (FR-031).
* Title or body text: version + 1, updated_at, and a snapshot of the state
  before the change when the rules of BR-016 say so. Formatting only:
  version + 1 and updated_at, no snapshot (SRS 4.6). A save that changes
  nothing changes nothing, not even the version.
* A save that would leave the note empty is 422 NOTE_EMPTY, so the database
  always has the last valid content. On leaving the editor with empty
  content the client asks finalize_to_trash instead: board mutex, then the
  note moves to the trash with its last content, version + 1, no
  updated_at and no snapshot.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.domain.notes import (
    ItemIn,
    ItemPatch,
    NoteType,
    check_body_length,
    has_valid_content,
    note_empty,
    validate_item_patches,
    validate_items,
    validate_title,
)
from app.domain.rich_text import clean_body
from app.models import Label, Note, NoteChecklistItem, NoteImage, NoteLabel
from app.services.board import lock_board, position_after, section_of, top_of_section
from app.services.versions import snapshot_before_save


@dataclass(frozen=True)
class ItemView:
    id: uuid.UUID
    text: str
    is_checked: bool
    # The item's place in the list regardless of its tick (P6-T01): unticking
    # puts it back here among the unchecked items (design document 4.3).
    sort_order: int


@dataclass(frozen=True)
class ImageView:
    id: uuid.UUID
    mime_type: str
    size_bytes: int


@dataclass(frozen=True)
class LabelRef:
    id: uuid.UUID
    name: str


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
    # When the note went to the trash; None outside the trash (P7-T03).
    trashed_at: datetime | None
    # Display order: unchecked first, then checked, each by sort_order.
    items: list[ItemView]
    # Display order (created_at, id), design document 4.7 (P6-T03).
    images: list[ImageView]
    # The linked labels (FR-028, P6-T06), in label order (created_at, id).
    labels: list[LabelRef]


@dataclass(frozen=True)
class StoredImage:
    """A checked image file already written to storage (P6-T03)."""

    key: str
    mime_type: str
    size_bytes: int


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
            NoteChecklistItem.sort_order,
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
        result.setdefault(r.note_id, []).append(ItemView(r.id, r.text, r.is_checked, r.sort_order))
    return result


async def _images_by_note(
    session: AsyncSession, note_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[ImageView]]:
    if not note_ids:
        return {}
    rows = await session.execute(
        select(NoteImage.note_id, NoteImage.id, NoteImage.mime_type, NoteImage.file_size_bytes)
        .where(NoteImage.note_id.in_(note_ids))
        .order_by(NoteImage.note_id, NoteImage.created_at.asc(), NoteImage.id.asc())
    )
    result: dict[uuid.UUID, list[ImageView]] = {}
    for r in rows:
        result.setdefault(r.note_id, []).append(ImageView(r.id, r.mime_type, r.file_size_bytes))
    return result


async def _labels_by_note(
    session: AsyncSession, note_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[LabelRef]]:
    if not note_ids:
        return {}
    rows = await session.execute(
        select(NoteLabel.note_id, Label.id, Label.name)
        .join(Label, Label.id == NoteLabel.label_id)
        .where(NoteLabel.note_id.in_(note_ids))
        .order_by(NoteLabel.note_id, Label.created_at.asc(), Label.id.asc())
    )
    result: dict[uuid.UUID, list[LabelRef]] = {}
    for r in rows:
        result.setdefault(r.note_id, []).append(LabelRef(r.id, r.name))
    return result


async def note_view(
    session: AsyncSession, note: Note, items: list[ItemView] | None = None
) -> NoteView:
    """The note with its items (loaded unless given), images and labels."""
    if items is None:
        items = (await _items_by_note(session, [note.id])).get(note.id, [])
    images = (await _images_by_note(session, [note.id])).get(note.id, [])
    labels = (await _labels_by_note(session, [note.id])).get(note.id, [])
    return _view(note, items, images, labels)


async def note_views(session: AsyncSession, notes: list[Note]) -> list[NoteView]:
    """Many notes at once, in the given order."""
    ids = [n.id for n in notes]
    items = await _items_by_note(session, ids)
    images = await _images_by_note(session, ids)
    labels = await _labels_by_note(session, ids)
    return [
        _view(n, items.get(n.id, []), images.get(n.id, []), labels.get(n.id, [])) for n in notes
    ]


def _view(
    note: Note, items: list[ItemView], images: list[ImageView], labels: list[LabelRef]
) -> NoteView:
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
        trashed_at=note.trashed_at,
        items=items,
        images=images,
        labels=labels,
    )


async def create_note(
    session: AsyncSession,
    user_id: uuid.UUID,
    *,
    note_type: NoteType,
    title: str,
    content_html: str | None,
    items: list[ItemIn],
    image: StoredImage | None = None,
) -> NoteView:
    """FR-015: a TEXT note (title and/or body) or a CHECKLIST note (title and/or items).

    A note never has both a body and items (chk_notes_checklist_no_body), so
    sending both is 422 BODY_AND_ITEMS. `image` is a file already written to
    storage (design document 4.7: the first image on a new note); a note with
    only an image is valid (BR-011, FR-025) and always TEXT.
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
    if image is not None and note_type != "TEXT":
        raise AppError(422, "NOTE_TYPE_MISMATCH")
    if not has_valid_content(
        clean_title, body[1] if body else None, clean_items, 1 if image else 0
    ):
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
        if image is not None:
            session.add(
                NoteImage(
                    note_id=note.id,
                    file_url=image.key,
                    mime_type=image.mime_type,
                    file_size_bytes=image.size_bytes,
                )
            )
        await session.flush()
        await session.refresh(note)
        return await note_view(session, note)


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
        return await note_view(session, note)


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
        views = await note_views(session, list(notes))
    return Board(
        pinned=[v for v in views if v.is_pinned],
        others=[v for v in views if not v.is_pinned],
    )


async def list_archived(session: AsyncSession, user_id: uuid.UUID) -> list[NoteView]:
    """The archive (FR-030, P7-T02), without paging.

    Order (design document 4.2, idx_notes_archived_board): sort_order, then
    created_at, then id, all descending; the latest archived note is first.
    """
    async with transaction(session):
        notes = (
            (
                await session.execute(
                    select(Note)
                    .where(Note.user_id == user_id, Note.status == "ARCHIVED")
                    .order_by(Note.sort_order.desc(), Note.created_at.desc(), Note.id.desc())
                    .execution_options(populate_existing=True)
                )
            )
            .scalars()
            .all()
        )
        return await note_views(session, list(notes))


# --- Editing (P5-T02) ---------------------------------------------------------


def version_conflict(current_version: int) -> AppError:
    return AppError(409, "VERSION_CONFLICT", {"current_version": current_version})


async def _lock_note(session: AsyncSession, user_id: uuid.UUID, note_id: uuid.UUID) -> Note:
    note = (
        await session.execute(
            select(Note)
            .where(Note.id == note_id, Note.user_id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()
    if note is None:
        raise note_not_found()
    return note


def _check_writable(note: Note, expected_version: int) -> None:
    if note.status == "TRASHED":
        raise AppError(409, "NOTE_IS_TRASHED")
    if note.version != expected_version:
        raise version_conflict(note.version)


async def _bump(
    session: AsyncSession,
    note: Note,
    expected_version: int,
    values: dict[str, object],
    *,
    touch_updated_at: bool,
) -> Note:
    """The write itself: compare and increment the version in one statement."""
    if touch_updated_at:
        values = {**values, "updated_at": func.now()}
    updated = (
        await session.execute(
            update(Note)
            .where(
                Note.id == note.id,
                Note.user_id == note.user_id,
                Note.version == expected_version,
            )
            .values(**values, version=Note.version + 1)
            .returning(Note)
            .execution_options(populate_existing=True, synchronize_session=False)
        )
    ).scalar_one_or_none()
    if updated is None:  # pragma: no cover - the row lock makes this unreachable
        raise version_conflict(note.version)
    return updated


async def update_content(
    session: AsyncSession,
    user_id: uuid.UUID,
    note_id: uuid.UUID,
    expected_version: int,
    *,
    title: str | None,
    body_given: bool,
    content_html: str | None,
    first_save_in_session: bool,
    items: list[ItemPatch] | None = None,
) -> NoteView:
    """FR-015, FR-017 and FR-023: a new title, body or checklist for the note.

    `items` (CHECKLIST only; None: unchanged) is the whole list in sort
    order: adding, editing, ticking, moving and deleting items, "untick all"
    and "delete ticked items" all arrive as one new list (A-33). Items keep
    their id; an item without an id is new; an item left out is deleted.
    """
    new_title = validate_title(title) if title is not None else None
    body = clean_body(content_html) if body_given else None
    if body is not None:
        check_body_length(body[1])
    new_items = validate_item_patches(items) if items is not None else None

    async with transaction(session):
        note = await _lock_note(session, user_id, note_id)
        _check_writable(note, expected_version)
        if body_given and content_html is not None and note.note_type != "TEXT":
            raise AppError(422, "NOTE_TYPE_MISMATCH")
        if new_items is not None and note.note_type != "CHECKLIST":
            raise AppError(422, "NOTE_TYPE_MISMATCH")

        final_title = note.title if new_title is None else new_title
        if body_given:
            final_html, final_plain = body if body is not None else (None, None)
        else:
            final_html, final_plain = note.content_html, note.content_plain_text
        item_rows = (await _items_by_note(session, [note.id])).get(note.id, [])
        image_count = (
            await session.execute(
                select(func.count()).select_from(NoteImage).where(NoteImage.note_id == note.id)
            )
        ).scalar_one()
        if new_items is not None:
            known = {i.id for i in item_rows}
            if any(i.id is not None and i.id not in known for i in new_items):
                raise AppError(422, "CHECKLIST_ITEM_NOT_FOUND")
            items_now = [ItemIn(i.text, i.is_checked) for i in new_items]
        else:
            items_now = [ItemIn(i.text, i.is_checked) for i in item_rows]
        if not has_valid_content(final_title, final_plain, items_now, int(image_count)):
            raise note_empty()

        items_changed = new_items is not None and _item_rows_change(item_rows, new_items)
        text_changed = (final_title, final_plain) != (note.title, note.content_plain_text) or (
            items_changed and _display(item_rows) != _display_patches(new_items or [])
        )
        format_changed = final_html != note.content_html
        if not (text_changed or format_changed or items_changed):
            return await note_view(session, note, item_rows)
        if text_changed:
            await snapshot_before_save(
                session,
                note,
                [(i.text, i.is_checked) for i in item_rows],
                first_save_in_session=first_save_in_session,
            )
        updated = await _bump(
            session,
            note,
            expected_version,
            {
                "title": final_title,
                "content_html": final_html,
                "content_plain_text": final_plain,
            },
            touch_updated_at=True,
        )
        if items_changed and new_items is not None:
            await _replace_items(session, note.id, item_rows, new_items)
            item_rows = (await _items_by_note(session, [note.id])).get(note.id, [])
        return await note_view(session, updated, item_rows)


def _logical(rows: list[ItemView]) -> list[ItemView]:
    return sorted(rows, key=lambda r: r.sort_order)


def _item_rows_change(rows: list[ItemView], new: list[ItemPatch]) -> bool:
    """Anything to store: a different list of ids, texts, ticks or order."""
    old = [(r.id, r.text, r.is_checked) for r in _logical(rows)]
    return old != [(i.id, i.text, i.is_checked) for i in new]


def _display(rows: list[ItemView]) -> list[tuple[str, bool]]:
    """What a snapshot records: text and tick in display order (design document 2.7)."""
    ordered = sorted(rows, key=lambda r: (r.is_checked, r.sort_order))
    return [(r.text, r.is_checked) for r in ordered]


def _display_patches(new: list[ItemPatch]) -> list[tuple[str, bool]]:
    ordered = sorted(enumerate(new), key=lambda p: (p[1].is_checked, p[0]))
    return [(i.text, i.is_checked) for _, i in ordered]


async def _replace_items(
    session: AsyncSession, note_id: uuid.UUID, rows: list[ItemView], new: list[ItemPatch]
) -> None:
    """Store the new list: sort_order 0, 1, 2, ... in list order.

    uq_checklist_note_sort_order is deferred, so renumbering in any order is
    fine inside the transaction. A row's updated_at changes only with it.
    """
    keep = {i.id for i in new if i.id is not None}
    gone = [r.id for r in rows if r.id not in keep]
    if gone:
        await session.execute(
            delete(NoteChecklistItem).where(
                NoteChecklistItem.note_id == note_id, NoteChecklistItem.id.in_(gone)
            )
        )
    current = {r.id: r for r in rows}
    for position, item in enumerate(new):
        if item.id is None:
            session.add(
                NoteChecklistItem(
                    note_id=note_id,
                    text=item.text,
                    is_checked=item.is_checked,
                    sort_order=position,
                )
            )
            continue
        row = current[item.id]
        if (row.text, row.is_checked, row.sort_order) != (item.text, item.is_checked, position):
            await session.execute(
                update(NoteChecklistItem)
                .where(NoteChecklistItem.id == item.id, NoteChecklistItem.note_id == note_id)
                .values(
                    text=item.text,
                    is_checked=item.is_checked,
                    sort_order=position,
                    updated_at=func.now(),
                )
                .execution_options(synchronize_session=False)
            )
    await session.flush()


async def finalize_to_trash(
    session: AsyncSession, user_id: uuid.UUID, note_id: uuid.UUID, expected_version: int
) -> NoteView:
    """Design document 4.5: the editor was left with empty content.

    The note keeps its last saved content and goes to the trash; pin is
    cleared (BR-024). Status changes leave updated_at alone (BR-023) and
    never snapshot (SRS 4.6).
    """
    async with transaction(session):
        await lock_board(session, user_id)
        note = await _lock_note(session, user_id, note_id)
        _check_writable(note, expected_version)
        updated = await _bump(
            session,
            note,
            expected_version,
            {
                "status": "TRASHED",
                "previous_status": note.status,
                "is_pinned": False,
                "trashed_at": func.now(),
            },
            touch_updated_at=False,
        )
        return await note_view(session, updated)


async def set_color(
    session: AsyncSession,
    user_id: uuid.UUID,
    note_id: uuid.UUID,
    expected_version: int,
    color_code: str,
) -> NoteView:
    """FR-026, BR-019: a palette colour (validated by the caller).

    version + 1 and updated_at (BR-023), no snapshot (SRS 4.6). The colour
    the note already has changes nothing, not even the version.
    """
    async with transaction(session):
        note = await _lock_note(session, user_id, note_id)
        _check_writable(note, expected_version)
        items = (await _items_by_note(session, [note.id])).get(note.id, [])
        if note.color_code == color_code:
            return await note_view(session, note, items)
        updated = await _bump(
            session, note, expected_version, {"color_code": color_code}, touch_updated_at=True
        )
        return await note_view(session, updated, items)


# --- Pin, unpin and manual order (P5-T05: FR-021, FR-030, BR-024) ------------


async def set_pinned(
    session: AsyncSession,
    user_id: uuid.UUID,
    note_id: uuid.UUID,
    expected_version: int,
    *,
    pinned: bool,
) -> NoteView:
    """FR-030 steps 1 and 2, BR-024.

    Pin puts the note on top of Pinned; an archived note becomes ACTIVE.
    Unpin puts an active note on top of Others. Either way the version goes
    up by one, updated_at stays (BR-023) and no snapshot is taken (SRS 4.6).
    Asking for the state the note is already in changes nothing.
    """
    async with transaction(session):
        await lock_board(session, user_id)
        note = await _lock_note(session, user_id, note_id)
        _check_writable(note, expected_version)
        items = (await _items_by_note(session, [note.id])).get(note.id, [])
        if pinned:
            if note.status == "ACTIVE" and note.is_pinned:
                return await note_view(session, note, items)
            values: dict[str, object] = {
                "status": "ACTIVE",
                "is_pinned": True,
                "sort_order": await top_of_section(session, user_id, "PINNED"),
            }
        else:
            if not note.is_pinned:
                return await note_view(session, note, items)
            values = {
                "is_pinned": False,
                "sort_order": await top_of_section(session, user_id, "OTHERS"),
            }
        updated = await _bump(session, note, expected_version, values, touch_updated_at=False)
        return await note_view(session, updated, items)


async def set_archived(
    session: AsyncSession,
    user_id: uuid.UUID,
    note_id: uuid.UUID,
    expected_version: int,
    *,
    archived: bool,
) -> NoteView:
    """FR-030 steps 3 and 4, BR-024.

    Archive: status ARCHIVED, is_pinned false, on top of the archive section.
    Unarchive: status ACTIVE, is_pinned stays false, on top of Others. Either
    way the version goes up by one, updated_at stays (BR-023) and no snapshot
    is taken (SRS 4.6). Asking for the state the note is already in changes
    nothing. A trashed note is read-only (409 NOTE_IS_TRASHED).
    """
    async with transaction(session):
        await lock_board(session, user_id)
        note = await _lock_note(session, user_id, note_id)
        _check_writable(note, expected_version)
        items = (await _items_by_note(session, [note.id])).get(note.id, [])
        if archived:
            if note.status == "ARCHIVED":
                return await note_view(session, note, items)
            values: dict[str, object] = {
                "status": "ARCHIVED",
                "is_pinned": False,
                "sort_order": await top_of_section(session, user_id, "ARCHIVED"),
            }
        else:
            if note.status != "ARCHIVED":
                return await note_view(session, note, items)
            values = {
                "status": "ACTIVE",
                "is_pinned": False,
                "sort_order": await top_of_section(session, user_id, "OTHERS"),
            }
        updated = await _bump(session, note, expected_version, values, touch_updated_at=False)
        return await note_view(session, updated, items)


async def move_note(
    session: AsyncSession,
    user_id: uuid.UUID,
    note_id: uuid.UUID,
    previous_id: uuid.UUID | None,
) -> NoteView:
    """FR-021: drop a card right after `previous_id` (None: first) in its section.

    Only inside Pinned or inside Others; the archive has no manual order in
    the MVP (design document 4.2). No If-Match: sort_order changes neither
    version nor updated_at nor history (SRS 4.6).
    """
    async with transaction(session):
        await lock_board(session, user_id)
        note = await _lock_note(session, user_id, note_id)
        section = section_of(note)
        if section is None:
            raise AppError(409, "NOTE_IS_TRASHED")
        if section == "ARCHIVED":
            raise AppError(422, "MOVE_NOT_ALLOWED")
        previous: Note | None = None
        if previous_id is not None:
            if previous_id == note_id:
                raise AppError(422, "MOVE_NOT_ALLOWED")
            previous = (
                await session.execute(
                    select(Note)
                    .where(Note.id == previous_id, Note.user_id == user_id)
                    .execution_options(populate_existing=True)
                )
            ).scalar_one_or_none()
            if previous is None:
                raise note_not_found()
            if section_of(previous) != section:
                raise AppError(422, "MOVE_ACROSS_SECTIONS")
        value = await position_after(session, user_id, section, note.id, previous)
        await session.execute(
            update(Note)
            .where(Note.id == note.id)
            .values(sort_order=value)
            .execution_options(synchronize_session=False)
        )
        await session.refresh(note)
        return await note_view(session, note)
