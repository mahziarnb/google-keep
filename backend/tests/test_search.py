"""Search and filter (P7-T01): FR-029, BR-022, BR-023, UC-005, NFR-010.

GET /api/search; design document 2.5 (normalize_persian_search).
"""

import uuid
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tests.test_labels import _new_label
from tests.test_note_images import _upload, storage_root  # noqa: F401 (fixture: files go to a temp dir)
from tests.test_note_labels import _link
from tests.test_notes import _headers, _signed_in
from tests.test_notes_color import _color
from tests.test_notes_edit import _new
from tests.test_notes_order import _set
from tests.test_profile_avatar import _image

pytestmark = pytest.mark.anyio


async def _search(client: httpx.AsyncClient, access: str, **params: Any) -> httpx.Response:
    return await client.get("/api/search", params=params, headers=_headers(access))


async def _ids(client: httpx.AsyncClient, access: str, **params: Any) -> list[str]:
    response = await _search(client, access, **params)
    assert response.status_code == 200, response.text
    return [n["id"] for n in response.json()["notes"]]


async def _dated(db_session: AsyncSession, note_id: str, day: int) -> None:
    """Give the note a distinct updated_at (now() is fixed inside a test transaction)."""
    await _set(db_session, note_id, updated_at=datetime(2026, 1, day, tzinfo=UTC))


async def _trash(db_session: AsyncSession, note_id: str) -> None:
    await db_session.execute(
        text(
            "UPDATE notes SET status = 'TRASHED', previous_status = 'ACTIVE', "
            "trashed_at = now() WHERE id = :id"
        ),
        {"id": uuid.UUID(note_id)},
    )


# --- FR-029 / BR-022: text ------------------------------------------------------------


async def test_fr029_partial_match_in_title_body_and_items(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    in_title = await _new(api_client, access, title="لیست خرید هفته")
    in_body = await _new(api_client, access, content_html="<p>باید خرید کنم</p>")
    in_item = await _new(
        api_client, access, note_type="CHECKLIST", items=[{"text": "نان"}, {"text": "خریدن شیر"}]
    )
    other = await _new(api_client, access, title="جلسه")
    for day, note_id in enumerate((in_title, in_body, in_item, other), start=1):
        await _dated(db_session, note_id, day)
    assert await _ids(api_client, access, q="خرید") == [in_item, in_body, in_title]
    assert other not in await _ids(api_client, access, q="خرید")


async def test_br022_normalizes_arabic_letters_and_english_case(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    persian = await _new(api_client, access, title="کتاب یادداشت")
    english = await _new(api_client, access, title="Meeting NOTES")
    # Arabic ك and ي in the query still find the Persian text, and vice versa.
    assert await _ids(api_client, access, q="كتاب يادداشت") == [persian]
    assert await _ids(api_client, access, q="meeting notes") == [english]
    assert await _ids(api_client, access, q="MEETING") == [english]
    arabic = await _new(api_client, access, title="كيف")
    assert await _ids(api_client, access, q="کیف") == [arabic]
    # Search does not change what is stored or shown.
    notes = (await _search(api_client, access, q="كيف")).json()["notes"]
    assert notes[0]["title"] == "كيف"


async def test_br022_wildcards_in_query_match_literally(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    percent = await _new(api_client, access, title="تخفیف 50% امروز")
    await _new(api_client, access, title="تخفیف 500 امروز")
    underscore = await _new(api_client, access, title="نام_کاربر")
    await _new(api_client, access, title="نام کاربر")
    assert await _ids(api_client, access, q="50%") == [percent]
    assert await _ids(api_client, access, q="م_ک") == [underscore]
    assert await _ids(api_client, access, q="\\") == []


async def test_fr029_blank_query_is_no_text_filter(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="الف")
    assert await _ids(api_client, access, q="   ") == [a]
    assert await _ids(api_client, access) == [a]


async def test_fr029_query_too_long_is_422(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await _search(api_client, access, q="a" * 201)
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


# --- FR-029: scope ----------------------------------------------------------------------


async def test_fr029_includes_archived_and_excludes_trash(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    active = await _new(api_client, access, title="سفر")
    archived = await _new(api_client, access, title="سفر قدیمی")
    trashed = await _new(api_client, access, title="سفر حذف‌شده")
    await _set(db_session, archived, status="ARCHIVED")
    await _trash(db_session, trashed)
    await _dated(db_session, active, 2)
    await _dated(db_session, archived, 1)
    assert await _ids(api_client, access, q="سفر") == [active, archived]
    assert trashed not in await _ids(api_client, access)


async def test_nfr010_search_never_returns_another_users_notes(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    other = await _signed_in(api_client, db_session, "+989120000002")
    mine = await _new(api_client, access, title="راز من")
    theirs = await _new(api_client, other, title="راز او")
    assert await _ids(api_client, access, q="راز") == [mine]
    assert await _ids(api_client, other, q="راز") == [theirs]
    # Another user's label id matches nothing.
    their_label = await _new_label(api_client, other, "کار")
    await _link(api_client, other, theirs, their_label)
    assert await _ids(api_client, access, label_id=their_label) == []


async def test_fr029_needs_a_session(api_client):
    response = await api_client.get("/api/search", headers={"Origin": _headers("x")["Origin"]})
    assert response.status_code == 401


# --- FR-029 / BR-022: link filter and type filter --------------------------------------------


async def test_br022_link_filter_patterns(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    http = await _new(api_client, access, title="http://example.com")
    https_body = await _new(api_client, access, content_html="<p>سایت HTTPS://Example.com/x</p>")
    www_item = await _new(
        api_client, access, note_type="CHECKLIST", items=[{"text": "دیدن www.example.com"}]
    )
    plain = await _new(api_client, access, title="example.com بدون پیشوند")
    no_scheme = await _new(api_client, access, title="ftp://file و wwwx")
    for day, note_id in enumerate((http, https_body, www_item), start=1):
        await _dated(db_session, note_id, day)
    found = await _ids(api_client, access, type="LINK")
    assert found == [www_item, https_body, http]
    assert plain not in found and no_scheme not in found


@pytest.mark.usefixtures("storage_root")
async def test_fr029_type_filter_checklist_and_image(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    checklist = await _new(api_client, access, note_type="CHECKLIST", items=[{"text": "a"}])
    with_image = await _new(api_client, access, title="عکس")
    response = await _upload(api_client, access, with_image, '"1"', _image("PNG", (8, 8)))
    assert response.status_code in (200, 201), response.text
    text_note = await _new(api_client, access, title="متن")
    assert await _ids(api_client, access, type="CHECKLIST") == [checklist]
    assert await _ids(api_client, access, type="IMAGE") == [with_image]
    both = await _ids(api_client, access, type=["CHECKLIST", "IMAGE"])
    assert sorted(both) == sorted([checklist, with_image])
    assert text_note not in both


# --- BR-023: combining filters --------------------------------------------------------------


async def test_br023_colour_label_and_link_combine_with_and_or(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    work = await _new_label(api_client, access, "کار")
    home = await _new_label(api_client, access, "شخصی")
    other_label = await _new_label(api_client, access, "سفر")
    # The UC-005 scenario: STORM + two labels + has link.
    hit_work = await _new(api_client, access, title="گزارش https://a.example")
    hit_home = await _new(api_client, access, title="خرید www.shop.example")
    wrong_colour = await _new(api_client, access, title="http://x.example")
    wrong_label = await _new(api_client, access, title="http://y.example")
    no_link = await _new(api_client, access, title="بدون لینک")
    for note_id in (hit_work, hit_home, no_link):
        assert (await _color(api_client, access, note_id, 1, "STORM")).status_code == 200
    assert (await _color(api_client, access, wrong_label, 1, "STORM")).status_code == 200
    await _link(api_client, access, hit_work, work)
    await _link(api_client, access, hit_home, home)
    await _link(api_client, access, wrong_colour, work)
    await _link(api_client, access, wrong_label, other_label)
    await _link(api_client, access, no_link, work)
    for day, note_id in enumerate((hit_work, hit_home), start=1):
        await _dated(db_session, note_id, day)
    found = await _ids(api_client, access, color="STORM", label_id=[work, home], type="LINK")
    assert found == [hit_home, hit_work]  # newest edit first
    # One label only: OR inside a category, AND between categories.
    assert await _ids(api_client, access, color="STORM", label_id=work, type="LINK") == [hit_work]
    # Two colours are ORed.
    assert sorted(
        await _ids(api_client, access, color=["STORM", "DEFAULT"], label_id=work)
    ) == sorted([hit_work, wrong_colour, no_link])
    # Text joins the filters with AND.
    assert await _ids(api_client, access, q="خرید", color="STORM", label_id=[work, home]) == [
        hit_home
    ]


async def test_br023_results_ordered_by_updated_at_desc_not_by_pin(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    old = await _new(api_client, access, title="یک")
    new = await _new(api_client, access, title="دو")
    mid = await _new(api_client, access, title="سه")
    await _set(db_session, old, is_pinned=True, updated_at=datetime(2026, 1, 1, tzinfo=UTC))
    await _dated(db_session, new, 3)
    await _dated(db_session, mid, 2)
    assert await _ids(api_client, access) == [new, mid, old]


async def test_fr029_invalid_filter_values_are_422(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    for params in ({"type": "VIDEO"}, {"color": "PINK"}, {"label_id": "nope"}):
        response = await _search(api_client, access, **params)
        assert response.status_code == 422, params
        assert response.json()["code"] == "VALIDATION_ERROR"


async def test_fr029_results_carry_labels_items_and_images(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    label = await _new_label(api_client, access, "کار")
    note_id = await _new(
        api_client, access, note_type="CHECKLIST", title="لیست", items=[{"text": "نان"}]
    )
    await _link(api_client, access, note_id, label)
    notes = (await _search(api_client, access, q="نان")).json()["notes"]
    assert [n["id"] for n in notes] == [note_id]
    assert notes[0]["items"][0]["text"] == "نان"
    assert notes[0]["labels"] == [{"id": label, "name": "کار"}]
