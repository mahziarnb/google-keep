"""Demo data script (P8-T05)."""

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from scripts import seed

pytestmark = pytest.mark.anyio


async def _counts(session: AsyncSession) -> tuple[int, int, int, int]:
    rows = await session.execute(
        text(
            "SELECT (SELECT count(*) FROM users WHERE phone_e164 = :p),"
            " (SELECT count(*) FROM notes), (SELECT count(*) FROM labels),"
            " (SELECT count(*) FROM note_labels)"
        ),
        {"p": seed.DEMO_PHONE},
    )
    return tuple(rows.one())


async def test_seed_idempotent(db_session: AsyncSession):
    assert await seed.seed(db_session) is True
    first = await _counts(db_session)
    assert first[0] == 1
    assert first[1] == len(seed.NOTES)
    assert first[2] == len(seed.LABEL_NAMES)

    # Running it again changes nothing.
    assert await seed.seed(db_session) is False
    assert await _counts(db_session) == first


async def test_seed_covers_text_checklist_labels_colours_pin_archive(db_session: AsyncSession):
    await seed.seed(db_session)
    kinds = {r[0] for r in await db_session.execute(text("SELECT DISTINCT note_type FROM notes"))}
    assert kinds == {"TEXT", "CHECKLIST"}
    colours = (
        await db_session.execute(text("SELECT count(DISTINCT color_code) FROM notes"))
    ).scalar_one()
    assert colours >= 5
    assert (
        await db_session.execute(text("SELECT count(*) FROM notes WHERE is_pinned"))
    ).scalar_one() == 2
    assert (
        await db_session.execute(text("SELECT count(*) FROM notes WHERE status = 'ARCHIVED'"))
    ).scalar_one() == 1
