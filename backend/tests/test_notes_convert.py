"""Converting the note type (P6-T02): FR-024, BR-013, BR-017, UC-005, SRS 4.6, A-34.

POST /api/notes/{id}/convert {to_type} with If-Match (design document 2.8).
"""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tests.test_notes import _headers, _row, _signed_in
from tests.test_notes_edit import OLD_AS_READ, _age, _new, _patch, _versions

pytestmark = pytest.mark.anyio


async def _convert(
    client: httpx.AsyncClient, access: str, note_id: str, if_match: str | None, to_type: str
) -> httpx.Response:
    headers = _headers(access)
    if if_match is not None:
        headers["If-Match"] = if_match
    return await client.post(
        f"/api/notes/{note_id}/convert", json={"to_type": to_type}, headers=headers
    )


def _shown(response: httpx.Response) -> list[tuple[str, bool]]:
    return [(i["text"], i["is_checked"]) for i in response.json()["items"]]


async def _images(db_session: AsyncSession, note_id: str) -> int:
    return int(
        (
            await db_session.execute(
                text("SELECT count(*) FROM note_images WHERE note_id = :id"),
                {"id": uuid.UUID(note_id)},
            )
        ).scalar_one()
    )


async def test_fr024_text_to_checklist(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(
        api_client,
        access,
        title="خرید",
        content_html="<h1>نان</h1><p>  <b>شیر</b> </p><p></p><p>تخم‌مرغ</p>",
    )
    response = await _convert(api_client, access, note_id, '"1"', "CHECKLIST")
    assert response.status_code == 200, response.text
    note = response.json()
    assert (note["note_type"], note["title"], note["content_html"]) == ("CHECKLIST", "خرید", None)
    # Formatting dropped, lines trimmed, the empty line ignored, order kept.
    assert _shown(response) == [("نان", False), ("شیر", False), ("تخم‌مرغ", False)]
    assert [i["sort_order"] for i in note["items"]] == [0, 1, 2]
    row = await _row(db_session, note_id)
    assert (row["content_html"], row["content_plain_text"]) == (None, None)


async def test_fr024_checklist_to_text(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(
        api_client,
        access,
        title="کارها",
        note_type="CHECKLIST",
        items=[{"text": "یک"}, {"text": "دو", "is_checked": True}, {"text": "<سه> & چهار"}],
    )
    response = await _convert(api_client, access, note_id, '"1"', "TEXT")
    assert response.status_code == 200, response.text
    note = response.json()
    assert (note["note_type"], note["title"], note["items"]) == ("TEXT", "کارها", [])
    # Display order: the ticked item last; ticks dropped; text escaped.
    assert note["content_html"] == "<p>یک</p><p>&lt;سه&gt; &amp; چهار</p><p>دو</p>"
    row = await _row(db_session, note_id)
    assert row["content_plain_text"] == "یک\n<سه> & چهار\nدو"
    remaining = await db_session.execute(
        text("SELECT count(*) FROM note_checklist_items WHERE note_id = :id"),
        {"id": uuid.UUID(note_id)},
    )
    assert remaining.scalar_one() == 0


async def test_fr024_round_trip_keeps_content(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, content_html="<p>الف</p><p>ب</p><p>ج</p>")
    to_list = await _convert(api_client, access, note_id, '"1"', "CHECKLIST")
    back = await _convert(api_client, access, note_id, '"2"', "TEXT")
    assert back.json()["content_html"] == "<p>الف</p><p>ب</p><p>ج</p>"
    again = await _convert(api_client, access, note_id, '"3"', "CHECKLIST")
    assert _shown(again) == _shown(to_list)


async def test_fr024_title_and_images_kept(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="عکس‌ها", content_html="<p>یک</p>")
    await db_session.execute(
        text(
            "INSERT INTO note_images (note_id, file_url, mime_type, file_size_bytes) "
            "VALUES (:id, 'notes/x.jpg', 'image/jpeg', 10)"
        ),
        {"id": uuid.UUID(note_id)},
    )
    await _convert(api_client, access, note_id, '"1"', "CHECKLIST")
    await _convert(api_client, access, note_id, '"2"', "TEXT")
    assert (await _row(db_session, note_id))["title"] == "عکس‌ها"
    assert await _images(db_session, note_id) == 1


async def test_fr024_title_only_note(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="فقط عنوان")
    to_list = await _convert(api_client, access, note_id, '"1"', "CHECKLIST")
    assert to_list.status_code == 200 and to_list.json()["items"] == []
    to_text = await _convert(api_client, access, note_id, '"2"', "TEXT")
    assert to_text.status_code == 200 and to_text.json()["content_html"] is None


async def test_fr024_same_type_changes_nothing(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, content_html="<p>متن</p>")
    response = await _convert(api_client, access, note_id, '"1"', "TEXT")
    assert response.status_code == 200
    assert response.headers["etag"] == '"1"'


async def test_br017_convert_limits(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    too_many = await _new(
        api_client, access, content_html="".join(f"<p>خط {n}</p>" for n in range(201))
    )
    too_long = await _new(api_client, access, content_html=f"<p>{'ب' * 501}</p><p>کوتاه</p>")
    for note_id, code in (
        (too_many, "CHECKLIST_TOO_MANY_ITEMS"),
        (too_long, "CHECKLIST_ITEM_TOO_LONG"),
    ):
        response = await _convert(api_client, access, note_id, '"1"', "CHECKLIST")
        assert response.status_code == 422
        assert response.json()["code"] == code
        # The original content stays unchanged (FR-024).
        row = await _row(db_session, note_id)
        assert (row["note_type"], row["version"]) == ("TEXT", 1)
        assert await _versions(db_session, note_id) == []


async def test_br017_checklist_to_text_too_long(api_client, db_session):
    # 40 items of 500 characters fit BR-017 (20,000), but the 39 newlines push
    # the text over BR-012: 422 CONTENT_TOO_LONG and nothing changes.
    access = await _signed_in(api_client, db_session)
    note_id = await _new(
        api_client, access, note_type="CHECKLIST", items=[{"text": "ج" * 500} for _ in range(40)]
    )
    response = await _convert(api_client, access, note_id, '"1"', "TEXT")
    assert response.status_code == 422
    assert response.json()["code"] == "CONTENT_TOO_LONG"
    assert (await _row(db_session, note_id))["note_type"] == "CHECKLIST"


async def test_matrix_46_convert(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="ع", content_html="<p>یک</p><p>دو</p>")
    await _age(db_session, note_id)
    response = await _convert(api_client, access, note_id, '"1"', "CHECKLIST")
    assert response.headers["etag"] == '"2"'
    row = await _row(db_session, note_id)
    assert row["version"] == 2
    assert str(row["updated_at"]) != OLD_AS_READ
    # A-34: the state before the change is always recorded.
    assert await _versions(db_session, note_id) == [
        {
            "title_snapshot": "ع",
            "note_type_snapshot": "TEXT",
            "content_plain_snapshot": {"text": "یک\nدو"},
        }
    ]


async def test_matrix_46_convert_snapshot_inside_session(api_client, db_session):
    # Within five minutes of a session's first save, a plain edit takes no
    # snapshot, but a conversion still records the text before it (A-34).
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, content_html="<p>اول</p>")
    await _patch(
        api_client, access, note_id, '"1"', content_html="<p>دوم</p>", first_save_in_session=True
    )
    await _convert(api_client, access, note_id, '"2"', "CHECKLIST")
    snapshots: list[dict[str, Any]] = await _versions(db_session, note_id)
    # Both rows share now() inside the test transaction, so compare as a set.
    assert sorted(v["content_plain_snapshot"]["text"] for v in snapshots) == ["اول", "دوم"]


async def test_fr024_version_conflict(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, content_html="<p>یک</p>")
    await _patch(api_client, access, note_id, '"1"', content_html="<p>دو</p>")
    response = await _convert(api_client, access, note_id, '"1"', "CHECKLIST")
    assert response.status_code == 409
    assert response.json() == {"code": "VERSION_CONFLICT", "detail": {"current_version": 2}}
    assert (await _row(db_session, note_id))["note_type"] == "TEXT"
    missing = await _convert(api_client, access, note_id, None, "CHECKLIST")
    assert missing.status_code == 428


async def test_fr024_trashed_and_other_users_note(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, content_html="<p>یک</p>")
    other = await _signed_in(api_client, db_session, "+989120000002")
    foreign = await _convert(api_client, other, note_id, '"1"', "CHECKLIST")
    assert foreign.status_code == 404
    await _patch(api_client, access, note_id, '"1"', finalize_empty_to_trash=True)
    trashed = await _convert(api_client, access, note_id, '"2"', "CHECKLIST")
    assert trashed.status_code == 409
    assert trashed.json()["code"] == "NOTE_IS_TRASHED"


async def test_fr024_invalid_type(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, content_html="<p>یک</p>")
    response = await _convert(api_client, access, note_id, '"1"', "IMAGE")
    assert response.status_code == 422


async def test_uc005_convert(api_client, db_session):
    # UC-005 steps 1 and 2: text -> checklist, tick 2 items, back to text:
    # the ticked items end up at the end and the checklist structure is gone.
    access = await _signed_in(api_client, db_session)
    note_id = await _new(
        api_client, access, content_html="<p>#کار گزارش</p><p>جلسه</p><p>ایمیل</p><p>خرید</p>"
    )
    as_list = await _convert(api_client, access, note_id, '"1"', "CHECKLIST")
    items = as_list.json()["items"]
    ticked = [
        {"id": i["id"], "text": i["text"], "is_checked": n in (0, 2)} for n, i in enumerate(items)
    ]
    assert (await _patch(api_client, access, note_id, '"2"', items=ticked)).status_code == 200
    as_text = await _convert(api_client, access, note_id, '"3"', "TEXT")
    assert as_text.json()["content_html"] == ("<p>جلسه</p><p>خرید</p><p>#کار گزارش</p><p>ایمیل</p>")
    assert as_text.json()["items"] == []
