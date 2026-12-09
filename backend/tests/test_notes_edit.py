"""Editing notes with optimistic locking (P5-T02).

FR-015, FR-017, BR-011, BR-013, BR-016, BR-023, NFR-007, UC-003; SRS 4.6;
design document 4.3 to 4.5.
"""

import asyncio
import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.main import create_app
from tests.helpers import make_settings
from tests.test_auth_sessions import PASSWORD_HASH, _login
from tests.test_notes import _create, _headers, _row, _signed_in

pytestmark = pytest.mark.anyio

OLD = "2026-01-01 00:00:00+00"
OLD_AS_READ = "2026-01-01 00:00:00+00:00"


async def _patch(
    client: httpx.AsyncClient, access: str, note_id: str, if_match: str | None, **body: Any
) -> httpx.Response:
    headers = _headers(access)
    if if_match is not None:
        headers["If-Match"] = if_match
    return await client.patch(f"/api/notes/{note_id}", json=body, headers=headers)


async def _new(client: httpx.AsyncClient, access: str, **body: Any) -> str:
    response = await _create(client, access, **body)
    assert response.status_code == 201, response.text
    note_id: str = response.json()["id"]
    return note_id


async def _age(db_session: AsyncSession, note_id: str) -> None:
    """Move updated_at into the past: inside one test transaction now() never moves."""
    await db_session.execute(
        text(f"UPDATE notes SET updated_at = '{OLD}' WHERE id = :id"), {"id": uuid.UUID(note_id)}
    )


async def _versions(db_session: AsyncSession, note_id: str) -> list[dict[str, Any]]:
    result = await db_session.execute(
        text(
            "SELECT title_snapshot, note_type_snapshot, content_plain_snapshot "
            "FROM note_versions WHERE note_id = :id ORDER BY created_at DESC, id DESC"
        ),
        {"id": uuid.UUID(note_id)},
    )
    return [dict(r) for r in result.mappings()]


# --- Design document 4.3: If-Match --------------------------------------------


async def test_fr017_if_match_required(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="الف")
    response = await _patch(api_client, access, note_id, None, title="ب")
    assert response.status_code == 428
    assert response.json()["code"] == "PRECONDITION_REQUIRED"


@pytest.mark.parametrize("value", ["*", "abc", '"0"', '"1", "2"', 'W/"1"', '"-1"', ""])
async def test_fr017_if_match_invalid(api_client, db_session, value):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="الف")
    response = await _patch(api_client, access, note_id, value, title="ب")
    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_IF_MATCH_HEADER"


async def test_fr017_version_conflict(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="الف")
    assert (await _patch(api_client, access, note_id, '"1"', title="ب")).status_code == 200
    response = await _patch(api_client, access, note_id, '"1"', title="ج")
    assert response.status_code == 409
    assert response.json() == {"code": "VERSION_CONFLICT", "detail": {"current_version": 2}}
    row = await _row(db_session, note_id)
    assert (row["title"], row["version"]) == ("ب", 2)


async def test_uc003_two_devices(api_client, db_session):
    # A note at version 3 is open on a laptop and a phone (UC-003).
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, content_html="<p>شروع</p>")
    await db_session.execute(
        text("UPDATE notes SET version = 3 WHERE id = :id"), {"id": uuid.UUID(note_id)}
    )
    laptop = await _patch(api_client, access, note_id, '"3"', content_html="<p>لپ‌تاپ</p>")
    assert laptop.status_code == 200
    assert laptop.headers["etag"] == '"4"'
    phone = await _patch(api_client, access, note_id, '"3"', content_html="<p>موبایل</p>")
    assert phone.status_code == 409
    assert phone.json()["detail"] == {"current_version": 4}
    # Nothing was overwritten: the laptop's text stays, the phone keeps its own.
    current = await api_client.get(f"/api/notes/{note_id}", headers=_headers(access))
    assert current.json()["content_html"] == "<p>لپ‌تاپ</p>"
    assert current.headers["etag"] == '"4"'


async def test_nfr007_version_update_atomic(
    client_for, migrated_engine: AsyncEngine, test_database_url
):
    # Five devices save on top of version 1 at the same moment: one wins.
    phone = "+989177770021"
    async with migrated_engine.begin() as conn:
        await conn.execute(
            text("INSERT INTO users (name, phone_e164, password_hash) VALUES ('هم‌زمان', :p, :h)"),
            {"p": phone, "h": PASSWORD_HASH},
        )
    client = client_for(create_app(make_settings(database_url=test_database_url)))
    try:
        access, _ = await _login(client, "0" + phone[3:])
        note_id = await _new(client, access, title="پایه")
        responses = await asyncio.gather(
            *(_patch(client, access, note_id, '"1"', title=f"دستگاه {n}") for n in range(5))
        )
        assert sorted(r.status_code for r in responses) == [200, 409, 409, 409, 409]
        winner = next(r for r in responses if r.status_code == 200).json()["title"]
        async with migrated_engine.connect() as conn:
            row = (
                await conn.execute(
                    text("SELECT title, version FROM notes WHERE id = :id"),
                    {"id": uuid.UUID(note_id)},
                )
            ).one()
        assert (row.title, row.version) == (winner, 2)
    finally:
        async with migrated_engine.begin() as conn:
            await conn.execute(text("DELETE FROM users WHERE phone_e164 = :p"), {"p": phone})


# --- SRS 4.6 matrix ---------------------------------------------------------------


async def test_matrix_46_title_body(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="قدیم", content_html="<p>متن قدیم</p>")
    await _age(db_session, note_id)
    response = await _patch(
        api_client,
        access,
        note_id,
        '"1"',
        title=" جدید ",
        content_html="<p>متن جدید</p>",
        first_save_in_session=True,
    )
    assert response.status_code == 200, response.text
    assert response.headers["etag"] == '"2"'
    assert response.json()["title"] == "جدید"
    row = await _row(db_session, note_id)
    assert row["version"] == 2
    assert str(row["updated_at"]) != OLD_AS_READ
    assert row["content_plain_text"] == "متن جدید"
    # The snapshot is the state before the change (design document 4.4).
    assert await _versions(db_session, note_id) == [
        {
            "title_snapshot": "قدیم",
            "note_type_snapshot": "TEXT",
            "content_plain_snapshot": {"text": "متن قدیم"},
        }
    ]


async def test_matrix_46_formatting(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, content_html="<p>سلام دنیا</p>")
    await _age(db_session, note_id)
    response = await _patch(
        api_client,
        access,
        note_id,
        '"1"',
        content_html="<h1>سلام <b>دنیا</b></h1>",
        first_save_in_session=True,
    )
    assert response.status_code == 200
    row = await _row(db_session, note_id)
    assert row["version"] == 2
    assert str(row["updated_at"]) != OLD_AS_READ
    assert row["content_html"] == "<h1>سلام <b>دنیا</b></h1>"
    assert await _versions(db_session, note_id) == []


async def test_matrix_46_no_change_keeps_version(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="ثابت", content_html="<p>x</p>")
    response = await _patch(api_client, access, note_id, '"1"', title="ثابت ")
    assert response.status_code == 200
    assert response.headers["etag"] == '"1"'
    assert (await _row(db_session, note_id))["version"] == 1


async def test_matrix_46_trash_on_exit(api_client, db_session):
    # Design document 4.5: version + 1, updated_at unchanged, no snapshot,
    # last content kept, pin cleared.
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="آخرین محتوا")
    await db_session.execute(
        text("UPDATE notes SET is_pinned = true WHERE id = :id"), {"id": uuid.UUID(note_id)}
    )
    await _age(db_session, note_id)
    response = await _patch(api_client, access, note_id, '"1"', finalize_empty_to_trash=True)
    assert response.status_code == 200, response.text
    assert response.headers["etag"] == '"2"'
    row = await _row(db_session, note_id)
    assert row["status"] == "TRASHED"
    assert row["previous_status"] == "ACTIVE"
    assert row["is_pinned"] is False
    assert row["trashed_at"] is not None
    assert row["title"] == "آخرین محتوا"
    assert str(row["updated_at"]) == OLD_AS_READ
    assert await _versions(db_session, note_id) == []


# --- BR-011 and FR-031 -----------------------------------------------------------


async def test_br011_emptying_save_rejected(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, content_html="<p>متن</p>")
    for body in ({"content_html": "<p>  </p>"}, {"content_html": None}):
        response = await _patch(api_client, access, note_id, '"1"', **body)
        assert response.status_code == 422
        assert response.json()["code"] == "NOTE_EMPTY"
    row = await _row(db_session, note_id)
    assert (row["content_plain_text"], row["version"]) == ("متن", 1)
    # With a title left, the body may go.
    ok = await _patch(api_client, access, note_id, '"1"', title="عنوان", content_html=None)
    assert ok.status_code == 200
    assert (await _row(db_session, note_id))["content_html"] is None


async def test_br012_edit_limits(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    long_title = await _patch(api_client, access, note_id, '"1"', title="ع" * 201)
    assert long_title.json()["code"] == "TITLE_TOO_LONG"
    long_body = await _patch(api_client, access, note_id, '"1"', content_html="ا" * 20_001)
    assert long_body.json()["code"] == "CONTENT_TOO_LONG"


async def test_fr031_trashed_note_is_read_only(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    await _patch(api_client, access, note_id, '"1"', finalize_empty_to_trash=True)
    for body in ({"title": "y"}, {"finalize_empty_to_trash": True}):
        response = await _patch(api_client, access, note_id, '"2"', **body)
        assert response.status_code == 409
        assert response.json()["code"] == "NOTE_IS_TRASHED"


async def test_fr015_finalize_alone(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    response = await _patch(
        api_client, access, note_id, '"1"', title="y", finalize_empty_to_trash=True
    )
    assert response.status_code == 422
    assert (await _row(db_session, note_id))["status"] == "ACTIVE"


async def test_fr015_checklist_has_no_body(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, note_type="CHECKLIST", items=[{"text": "نان"}])
    response = await _patch(api_client, access, note_id, '"1"', content_html="<p>x</p>")
    assert response.status_code == 422
    assert response.json()["code"] == "NOTE_TYPE_MISMATCH"
    renamed = await _patch(
        api_client, access, note_id, '"1"', title="خرید", first_save_in_session=True
    )
    assert renamed.status_code == 200
    assert await _versions(db_session, note_id) == [
        {
            "title_snapshot": "",
            "note_type_snapshot": "CHECKLIST",
            "content_plain_snapshot": {"items": [{"text": "نان", "is_checked": False}]},
        }
    ]


async def test_nfr010_edit_other_users_note(api_client, db_session):
    owner = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, owner, title="خصوصی")
    other = await _signed_in(api_client, db_session, "+989120000002")
    for body in ({"title": "دزدی"}, {"finalize_empty_to_trash": True}):
        response = await _patch(api_client, other, note_id, '"1"', **body)
        assert response.status_code == 404
        assert response.json()["code"] == "NOTE_NOT_FOUND"
    assert (await _row(db_session, note_id))["title"] == "خصوصی"


# --- BR-016: snapshots taken on save -----------------------------------------------


async def test_br016_no_snapshot_without_trigger(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="یک")
    await _patch(api_client, access, note_id, '"1"', title="دو", first_save_in_session=True)
    # Second save in the same session, within five minutes: no snapshot.
    await _patch(api_client, access, note_id, '"2"', title="سه")
    assert [v["title_snapshot"] for v in await _versions(db_session, note_id)] == ["یک"]


async def test_br016_five_minute_snapshot(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="یک")
    await _patch(api_client, access, note_id, '"1"', title="دو", first_save_in_session=True)
    await db_session.execute(
        text("UPDATE note_versions SET created_at = now() - interval '5 minutes'")
    )
    await _patch(api_client, access, note_id, '"2"', title="سه")
    assert [v["title_snapshot"] for v in await _versions(db_session, note_id)] == ["دو", "یک"]


async def test_br016_no_duplicate_snapshot(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="یک")
    await _patch(api_client, access, note_id, '"1"', title="دو", first_save_in_session=True)
    await _patch(api_client, access, note_id, '"2"', title="یک")
    # A new session starts from "یک", which equals the last snapshot.
    await _patch(api_client, access, note_id, '"3"', title="سه", first_save_in_session=True)
    assert [v["title_snapshot"] for v in await _versions(db_session, note_id)] == ["یک"]


async def test_br016_keeps_30_snapshots(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="آخر")
    await db_session.execute(
        text(
            "INSERT INTO note_versions (note_id, note_type_snapshot, title_snapshot, "
            "content_plain_snapshot, created_at) "
            "SELECT :id, 'TEXT', 'قدیمی ' || n, '{\"text\": \"\"}', now() - n * interval '1 hour' "
            "FROM generate_series(1, 30) AS n"
        ),
        {"id": uuid.UUID(note_id)},
    )
    await _patch(api_client, access, note_id, '"1"', title="تازه", first_save_in_session=True)
    titles = [v["title_snapshot"] for v in await _versions(db_session, note_id)]
    assert len(titles) == 30
    assert titles[0] == "آخر"
    assert "قدیمی 30" not in titles and "قدیمی 29" in titles
