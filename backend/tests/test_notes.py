"""Notes: create, read and the board list (P5-T01).

FR-015, BR-011, BR-012, NFR-010; design document 4.1 and 4.2.
"""

import asyncio
import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.main import create_app
from app.security.cookies import ACCESS_COOKIE
from app.services.board import SORT_LIMIT, STEP
from tests.helpers import make_settings
from tests.test_auth_sessions import ORIGIN, PASSWORD_HASH, _insert_user, _login

pytestmark = pytest.mark.anyio


def _headers(access: str) -> dict[str, str]:
    return {"Origin": ORIGIN, "Cookie": f"{ACCESS_COOKIE.name}={access}"}


async def _signed_in(
    api_client: httpx.AsyncClient, db_session: AsyncSession, phone: str = "+989123456789"
) -> str:
    await _insert_user(db_session, phone)
    access, _ = await _login(api_client, "0" + phone[3:])
    return access


async def _create(client: httpx.AsyncClient, access: str, **body: Any) -> httpx.Response:
    return await client.post("/api/notes", json=body, headers=_headers(access))


async def _board(client: httpx.AsyncClient, access: str) -> dict[str, Any]:
    response = await client.get("/api/notes", headers=_headers(access))
    assert response.status_code == 200, response.text
    data: dict[str, Any] = response.json()
    return data


async def _row(db_session: AsyncSession, note_id: str) -> dict[str, Any]:
    result = await db_session.execute(
        text("SELECT * FROM notes WHERE id = :id"), {"id": uuid.UUID(note_id)}
    )
    return dict(result.mappings().one())


# --- FR-015: create ---------------------------------------------------------


async def test_fr015_create_text_note(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await _create(
        api_client, access, title="  خرید  ", content_html="<p>نان و <b>شیر</b></p>"
    )
    assert response.status_code == 201, response.text
    assert response.headers["etag"] == '"1"'
    note = response.json()
    assert note["note_type"] == "TEXT"
    assert note["title"] == "خرید"
    assert note["content_html"] == "<p>نان و <b>شیر</b></p>"
    assert note["color_code"] == "DEFAULT"
    assert note["is_pinned"] is False
    assert note["status"] == "ACTIVE"
    assert note["version"] == 1
    assert note["items"] == []
    row = await _row(db_session, note["id"])
    assert row["content_plain_text"] == "نان و شیر"
    assert row["sort_order"] == STEP


async def test_fr015_create_checklist_note(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await _create(
        api_client,
        access,
        note_type="CHECKLIST",
        items=[
            {"text": " نان "},
            {"text": "   "},
            {"text": "شیر", "is_checked": True},
            {"text": "تخم‌مرغ"},
        ],
    )
    assert response.status_code == 201, response.text
    note = response.json()
    assert note["note_type"] == "CHECKLIST"
    assert note["content_html"] is None
    # Empty items are dropped; unchecked first, then checked (display order).
    assert [(i["text"], i["is_checked"]) for i in note["items"]] == [
        ("نان", False),
        ("تخم‌مرغ", False),
        ("شیر", True),
    ]
    row = await _row(db_session, note["id"])
    assert row["content_html"] is None and row["content_plain_text"] is None


async def test_fr015_title_only_note_is_text(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await _create(api_client, access, title="فقط عنوان")
    assert response.status_code == 201
    assert response.json()["note_type"] == "TEXT"
    row = await _row(db_session, response.json()["id"])
    assert row["content_html"] is None and row["content_plain_text"] is None


async def test_fr015_body_and_items_together_rejected(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    text_with_items = await _create(
        api_client, access, content_html="<p>متن</p>", items=[{"text": "آیتم"}]
    )
    checklist_with_body = await _create(
        api_client, access, note_type="CHECKLIST", content_html="<p>متن</p>", items=[{"text": "a"}]
    )
    for response in (text_with_items, checklist_with_body):
        assert response.status_code == 422
        assert response.json()["code"] == "BODY_AND_ITEMS"


async def test_fr015_new_note_goes_on_top_of_others(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    first = (await _create(api_client, access, title="اول")).json()
    second = (await _create(api_client, access, title="دوم")).json()
    board = await _board(api_client, access)
    assert [n["id"] for n in board["others"]] == [second["id"], first["id"]]
    assert (await _row(db_session, second["id"]))["sort_order"] == 2 * STEP


async def test_fr015_requires_login(api_client):
    response = await api_client.post("/api/notes", json={"title": "x"}, headers={"Origin": ORIGIN})
    assert response.status_code == 401


# --- BR-011: empty notes are not stored --------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"title": "   \t "},
        {"content_html": "<p> </p><p>\t</p><h1></h1>"},
        {"content_html": "<p><b>  </b></p>"},
        {"content_html": "<script>alert(1)</script>"},
        {"note_type": "CHECKLIST", "items": [{"text": "  "}, {"text": "\n"}]},
        {"note_type": "CHECKLIST", "items": []},
    ],
)
async def test_br011_empty_detection(api_client, db_session, body):
    access = await _signed_in(api_client, db_session)
    response = await _create(api_client, access, **body)
    assert response.status_code == 422
    assert response.json()["code"] == "NOTE_EMPTY"
    count = (await db_session.execute(text("SELECT count(*) FROM notes"))).scalar_one()
    assert count == 0


# --- BR-012: limits ---------------------------------------------------------


async def test_br012_limits(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    # Title: 200 characters after trimming.
    assert (await _create(api_client, access, title=" " + "ع" * 200 + " ")).status_code == 201
    too_long = await _create(api_client, access, title="ع" * 201)
    assert too_long.status_code == 422
    assert too_long.json()["code"] == "TITLE_TOO_LONG"
    # Body: 20,000 visible characters; formatting is not counted.
    formatted = "<p>" + "<b>ا</b>" * 20_000 + "</p>"
    assert (await _create(api_client, access, content_html=formatted)).status_code == 201
    over = await _create(api_client, access, content_html="<p>" + "ا" * 20_001 + "</p>")
    assert over.status_code == 422
    assert over.json()["code"] == "CONTENT_TOO_LONG"
    # Newlines between paragraphs count as visible characters.
    lines = "<p>" + "ا" * 10_000 + "</p><p>" + "ا" * 10_000 + "</p>"
    assert (await _create(api_client, access, content_html=lines)).json()["code"] == (
        "CONTENT_TOO_LONG"
    )


async def test_br012_checklist_limits(api_client, db_session):
    access = await _signed_in(api_client, db_session)

    async def checklist(items: list[dict[str, Any]]) -> httpx.Response:
        return await _create(api_client, access, note_type="CHECKLIST", items=items)

    ok = await checklist([{"text": str(n)} for n in range(200)] + [{"text": " "}])
    assert ok.status_code == 201 and len(ok.json()["items"]) == 200
    assert (await checklist([{"text": str(n)} for n in range(201)])).json()["code"] == (
        "CHECKLIST_TOO_MANY_ITEMS"
    )
    assert (await checklist([{"text": "a" * 500}])).status_code == 201
    assert (await checklist([{"text": "a" * 501}])).json()["code"] == "CHECKLIST_ITEM_TOO_LONG"
    total = await checklist([{"text": "a" * 500} for _ in range(41)])
    assert total.json()["code"] == "CONTENT_TOO_LONG"


# --- FR-015: read with ETag ---------------------------------------------------


async def test_fr015_read_note_with_etag(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    created = (await _create(api_client, access, title="خواندن")).json()
    await db_session.execute(
        text("UPDATE notes SET version = 7 WHERE id = :id"), {"id": uuid.UUID(created["id"])}
    )
    response = await api_client.get(f"/api/notes/{created['id']}", headers=_headers(access))
    assert response.status_code == 200
    assert response.headers["etag"] == '"7"'
    assert response.json()["version"] == 7
    assert response.json()["title"] == "خواندن"


async def test_fr015_read_trashed_note_allowed(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    created = (await _create(api_client, access, title="سطل")).json()
    await db_session.execute(
        text(
            "UPDATE notes SET status = 'TRASHED', previous_status = 'ACTIVE', "
            "trashed_at = now() WHERE id = :id"
        ),
        {"id": uuid.UUID(created["id"])},
    )
    response = await api_client.get(f"/api/notes/{created['id']}", headers=_headers(access))
    assert response.status_code == 200
    assert response.json()["status"] == "TRASHED"
    assert (await _board(api_client, access))["others"] == []


async def test_fr015_missing_note_is_404(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await api_client.get(f"/api/notes/{uuid.uuid4()}", headers=_headers(access))
    assert response.status_code == 404
    assert response.json()["code"] == "NOTE_NOT_FOUND"


# --- Board list ---------------------------------------------------------------


async def test_fr015_board_pinned_and_others_in_order(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    ids = [(await _create(api_client, access, title=f"n{n}")).json()["id"] for n in range(4)]
    # n1 pinned; n3 archived; a tie on sort_order falls back to created_at, id.
    await db_session.execute(
        text("UPDATE notes SET is_pinned = true WHERE id = :id"), {"id": uuid.UUID(ids[1])}
    )
    await db_session.execute(
        text("UPDATE notes SET status = 'ARCHIVED' WHERE id = :id"), {"id": uuid.UUID(ids[3])}
    )
    board = await _board(api_client, access)
    assert [n["id"] for n in board["pinned"]] == [ids[1]]
    assert [n["id"] for n in board["others"]] == [ids[2], ids[0]]


async def test_fr015_board_includes_checklist_items(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    await _create(api_client, access, note_type="CHECKLIST", items=[{"text": "یک"}])
    board = await _board(api_client, access)
    assert [i["text"] for i in board["others"][0]["items"]] == ["یک"]


# --- NFR-010: isolation ---------------------------------------------------------


async def test_nfr010_notes_idor(api_client, db_session):
    owner = await _signed_in(api_client, db_session)
    note = (await _create(api_client, owner, title="خصوصی")).json()
    other = await _signed_in(api_client, db_session, "+989120000002")
    response = await api_client.get(f"/api/notes/{note['id']}", headers=_headers(other))
    assert response.status_code == 404
    assert response.json()["code"] == "NOTE_NOT_FOUND"
    assert await _board(api_client, other) == {"pinned": [], "others": []}
    assert len((await _board(api_client, owner))["others"]) == 1


# --- Design document 4.2: sort_order overflow --------------------------------


async def test_fr021_create_renumbers_section_near_limit(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = (await _create(api_client, access, title="a")).json()
    b = (await _create(api_client, access, title="b")).json()
    await db_session.execute(
        text("UPDATE notes SET sort_order = :v WHERE id = :id"),
        {"v": SORT_LIMIT - 10, "id": uuid.UUID(b["id"])},
    )
    before = await _row(db_session, a["id"])
    c = (await _create(api_client, access, title="c")).json()
    board = await _board(api_client, access)
    assert [n["id"] for n in board["others"]] == [c["id"], b["id"], a["id"]]
    orders = [(await _row(db_session, n))["sort_order"] for n in (a["id"], b["id"], c["id"])]
    assert orders == [STEP, 2 * STEP, 3 * STEP]
    # Renumbering changes neither version nor updated_at (design document 4.2).
    after = await _row(db_session, a["id"])
    assert (after["version"], after["updated_at"]) == (before["version"], before["updated_at"])


# --- Design document 4.1: board mutex -----------------------------------------


async def test_fr015_concurrent_creates_get_distinct_positions(
    client_for, migrated_engine: AsyncEngine, test_database_url
):
    # Without the board mutex two creates could read the same MAX(sort_order).
    phone = "+989177770011"
    async with migrated_engine.begin() as conn:
        await conn.execute(
            text("INSERT INTO users (name, phone_e164, password_hash) VALUES ('هم‌زمان', :p, :h)"),
            {"p": phone, "h": PASSWORD_HASH},
        )
    client = client_for(create_app(make_settings(database_url=test_database_url)))
    try:
        access, _ = await _login(client, "0" + phone[3:])
        responses = await asyncio.gather(
            *(_create(client, access, title=f"n{n}") for n in range(5))
        )
        assert [r.status_code for r in responses] == [201] * 5
        async with migrated_engine.connect() as conn:
            orders = (
                (
                    await conn.execute(
                        text(
                            "SELECT n.sort_order FROM notes n JOIN users u ON u.id = n.user_id "
                            "WHERE u.phone_e164 = :p ORDER BY 1"
                        ),
                        {"p": phone},
                    )
                )
                .scalars()
                .all()
            )
        assert orders == [STEP * k for k in range(1, 6)]
    finally:
        async with migrated_engine.begin() as conn:
            await conn.execute(text("DELETE FROM users WHERE phone_e164 = :p"), {"p": phone})
