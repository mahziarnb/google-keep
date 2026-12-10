"""Demo data for Development: one user with text notes, checklists, labels and colours (P8-T05).

Run from backend/ against the Development database (published on 127.0.0.1,
port DB_HOST_PORT, ADR-014):

    APP_ENV=development DATABASE_URL=postgresql+asyncpg://USER:PASS@127.0.0.1:5433/DB \\
        uv run python -m scripts.seed

The script goes through the same services as the API, so every note obeys the
same rules (BR-012, BR-017, BR-019) and the board order matches a hand-made
board. It is idempotent: if the demo user already exists it changes nothing.
It refuses to run unless APP_ENV is `development`, because the demo account
has a password that is written in this file.
"""

import asyncio
import os
import sys

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import make_engine, make_session_factory
from app.domain.notes import ColorCode, ItemIn
from app.models import User
from app.security.passwords import hash_password_async
from app.services import labels as label_service
from app.services import note_labels, notes

DEMO_NAME = "کاربر نمونه"
DEMO_PHONE = "+989120000000"  # logs in as 09120000000
DEMO_PASSWORD = "demoPass2026"  # Development only (see the guard in main())

LABEL_NAMES = ("کار", "خانه", "ایده")


def _text(
    title: str,
    html: str,
    *,
    labels: tuple[str, ...] = (),
    color: ColorCode = "DEFAULT",
    pinned: bool = False,
    archived: bool = False,
) -> dict[str, object]:
    return {
        "kind": "TEXT",
        "title": title,
        "html": html,
        "items": [],
        "labels": labels,
        "color": color,
        "pinned": pinned,
        "archived": archived,
    }


def _checklist(
    title: str,
    items: list[tuple[str, bool]],
    *,
    labels: tuple[str, ...] = (),
    color: ColorCode = "DEFAULT",
    pinned: bool = False,
) -> dict[str, object]:
    return {
        "kind": "CHECKLIST",
        "title": title,
        "html": None,
        "items": [ItemIn(text=t, is_checked=c) for t, c in items],
        "labels": labels,
        "color": color,
        "pinned": pinned,
        "archived": False,
    }


# Listed from the oldest to the newest: each new note goes on top of its section.
NOTES: list[dict[str, object]] = [
    _text(
        "ایده‌های پروژه",
        "<p>یک اپلیکیشن یادداشت ساده و فارسی #ایده</p><p>با رنگ، برچسب و چک‌لیست.</p>",
        labels=("ایده",),
        color="MINT",
    ),
    _text(
        "Meeting notes جلسه",
        "<p>Call Ali at 10:30 درباره پروژه</p>"
        "<p>جلسه با team در https://example.com ساعت 10:30</p>",
        labels=("کار",),
        color="SAND",
    ),
    _checklist(
        "خرید هفته",
        [
            ("شیر و ماست", False),
            ("نان سنگک", False),
            ("سبزی خوردن", False),
            ("پنیر", True),
            ("گردو", True),
        ],
        labels=("خانه",),
        color="PEACH",
    ),
    _text(
        "نمونه قالب‌بندی",
        "<h2>عنوان بزرگ</h2><p>متن <strong>پررنگ</strong>، <em>مورب</em> و <u>زیرخط‌دار</u>.</p>",
        color="FOG",
    ),
    _checklist(
        "کارهای امروز",
        [("پاسخ به ایمیل‌ها", False), ("مرور گزارش", False), ("تماس با مادر", True)],
        labels=("کار",),
        color="CORAL",
        pinned=True,
    ),
    _text(
        "رمز وای‌فای مهمان",
        "<p>برای مهمان‌ها: <strong>guest-2026</strong></p>",
        labels=("خانه",),
        color="CHALK",
        pinned=True,
    ),
    _text("یادداشت قدیمی", "<p>این یادداشت آرشیو شده است.</p>", archived=True),
]


async def seed(session: AsyncSession) -> bool:
    """Create the demo user and notes; return False (and change nothing) if they exist."""
    exists = (await session.execute(select(User.id).where(User.phone_e164 == DEMO_PHONE))).first()
    if exists is not None:
        return False

    password_hash = await hash_password_async(DEMO_PASSWORD)
    user = User(name=DEMO_NAME, phone_e164=DEMO_PHONE, password_hash=password_hash)
    session.add(user)
    await session.flush()

    label_ids = {}
    for name in LABEL_NAMES:
        label_ids[name] = (await label_service.create_label(session, user.id, name)).id

    for spec in NOTES:
        items = spec["items"]
        assert isinstance(items, list)
        view = await notes.create_note(
            session,
            user.id,
            note_type="CHECKLIST" if spec["kind"] == "CHECKLIST" else "TEXT",
            title=str(spec["title"]),
            content_html=spec["html"] if isinstance(spec["html"], str) else None,
            items=items,
        )
        label_names = spec["labels"]
        assert isinstance(label_names, tuple)
        for name in label_names:
            view = await note_labels.set_label(
                session, user.id, view.id, label_ids[name], linked=True
            )
        color = spec["color"]
        assert isinstance(color, str)
        if color != "DEFAULT":
            view = await notes.set_color(session, user.id, view.id, view.version, color)
        if spec["pinned"]:
            view = await notes.set_pinned(session, user.id, view.id, view.version, pinned=True)
        if spec["archived"]:
            view = await notes.set_archived(session, user.id, view.id, view.version, archived=True)
    await session.commit()
    return True


async def main() -> int:
    if os.environ.get("APP_ENV", "").strip().lower() != "development":
        print("Refusing to run: the demo account has a known password; set APP_ENV=development.")
        return 2
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        print("DATABASE_URL is required.")
        return 2
    engine = make_engine(database_url)
    try:
        async with make_session_factory(engine)() as session:
            created = await seed(session)
    finally:
        await engine.dispose()
    if created:
        print(f"Demo user created. Log in with 09120000000 and the password {DEMO_PASSWORD}.")
    else:
        print("Demo user already exists; nothing changed.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
