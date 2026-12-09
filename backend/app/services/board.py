"""Board mutex and card order (design document 4.1 and 4.2, FR-021).

Every operation that changes which notes are on the board, or where, first
takes the user's board mutex: SELECT ... FROM users FOR NO KEY UPDATE. Only
then are notes rows locked (ORDER BY id), so two transactions never wait on
each other in a cycle.

A board section is (status, is_pinned): Pinned and Others for ACTIVE notes,
and one section for ARCHIVED notes. A card that enters a section goes on top:
COALESCE(MAX(sort_order), 0) + 1000. Sums are done in Python (unbounded
integers) and checked against SORT_LIMIT before saving; a section whose top
value would leave the range is renumbered first, from the bottom card (1000)
to the top (N * 1000), without touching version or updated_at.
"""

import uuid
from typing import Literal

from sqlalchemy import ColumnElement, func, select, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Note, User

Section = Literal["PINNED", "OTHERS", "ARCHIVED"]

STEP = 1000
SORT_LIMIT = 9_000_000_000_000_000_000  # design document 4.2; BIGINT max is ~9.22e18


async def lock_board(session: AsyncSession, user_id: uuid.UUID) -> None:
    """The board mutex (design document 4.1). Call inside the transaction, first."""
    await session.execute(select(User.id).where(User.id == user_id).with_for_update(key_share=True))


def _in_section(user_id: uuid.UUID, section: Section) -> list[ColumnElement[bool]]:
    if section == "ARCHIVED":
        return [Note.user_id == user_id, Note.status == "ARCHIVED"]
    return [
        Note.user_id == user_id,
        Note.status == "ACTIVE",
        Note.is_pinned.is_(section == "PINNED"),
    ]


async def renumber_section(session: AsyncSession, user_id: uuid.UUID, section: Section) -> None:
    """Spread the section out again: bottom card 1000, ..., top card N * 1000.

    Display order is kept (sort_order, created_at, id descending, design
    document 4.2); version and updated_at do not change. Needs lock_board.
    """
    ranked = (
        select(
            Note.id,
            (
                func.row_number().over(
                    order_by=(Note.sort_order.asc(), Note.created_at.asc(), Note.id.asc())
                )
                * STEP
            ).label("new_order"),
        )
        .where(*_in_section(user_id, section))
        .subquery()
    )
    await session.execute(
        update(Note)
        .where(Note.id == ranked.c.id)
        .values(sort_order=ranked.c.new_order)
        .execution_options(synchronize_session=False)
    )


async def top_of_section(session: AsyncSession, user_id: uuid.UUID, section: Section) -> int:
    """The sort_order that puts a card on top of the section. Needs lock_board."""
    current = (
        await session.execute(
            select(func.coalesce(func.max(Note.sort_order), 0)).where(
                *_in_section(user_id, section)
            )
        )
    ).scalar_one()
    value = int(current) + STEP
    if abs(value) > SORT_LIMIT:
        await renumber_section(session, user_id, section)
        count = (
            await session.execute(
                select(func.count()).select_from(Note).where(*_in_section(user_id, section))
            )
        ).scalar_one()
        value = (int(count) + 1) * STEP
    return value


def section_of(note: Note) -> Section | None:
    """The board section a note is in; None for a trashed note."""
    if note.status == "ARCHIVED":
        return "ARCHIVED"
    if note.status == "ACTIVE":
        return "PINNED" if note.is_pinned else "OTHERS"
    return None


async def position_after(
    session: AsyncSession,
    user_id: uuid.UUID,
    section: Section,
    moving_id: uuid.UUID,
    previous: Note | None,
) -> int:
    """sort_order that shows the moving card right after `previous` (FR-021).

    None means first in the section. Between two cards the midpoint is
    used; when there is no room left (or the value would leave the range),
    the section is renumbered once and the position computed again
    (design document 4.2). Needs lock_board.
    """
    for attempt in range(2):
        value = await _try_position(session, user_id, section, moving_id, previous)
        if value is not None:
            return value
        if attempt == 0:
            await renumber_section(session, user_id, section)
            if previous is not None:
                await session.refresh(previous, ["sort_order"])
    raise AssertionError("no position after renumbering")  # pragma: no cover


async def _try_position(
    session: AsyncSession,
    user_id: uuid.UUID,
    section: Section,
    moving_id: uuid.UUID,
    previous: Note | None,
) -> int | None:
    others = [*_in_section(user_id, section), Note.id != moving_id]
    if previous is None:
        top = (
            await session.execute(
                select(func.coalesce(func.max(Note.sort_order), 0)).where(*others)
            )
        ).scalar_one()
        value = int(top) + STEP
        return value if abs(value) <= SORT_LIMIT else None
    key = tuple_(Note.sort_order, Note.created_at, Note.id)
    following = (
        await session.execute(
            select(Note.sort_order)
            .where(*others, key < tuple_(previous.sort_order, previous.created_at, previous.id))
            .order_by(Note.sort_order.desc(), Note.created_at.desc(), Note.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if following is None:
        value = previous.sort_order - STEP
        return value if abs(value) <= SORT_LIMIT else None
    if previous.sort_order - following < 2:
        return None
    return (previous.sort_order + following) // 2
