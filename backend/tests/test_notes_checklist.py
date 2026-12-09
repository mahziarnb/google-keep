"""Checklist items (P6-T01): FR-023, BR-011, BR-013, BR-016, BR-017, FR-031, NFR-010.

The whole list arrives in PATCH /api/notes/{id} as `items`, in sort order
(A-33). SRS 4.6: every item change checks If-Match, adds 1 to the version,
touches updated_at and snapshots under the rules of BR-016.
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


async def _checklist(client: httpx.AsyncClient, access: str, *texts: str) -> tuple[str, list[Any]]:
    note_id = await _new(client, access, note_type="CHECKLIST", items=[{"text": t} for t in texts])
    note = (await client.get(f"/api/notes/{note_id}", headers=_headers(access))).json()
    return note_id, note["items"]


def _shown(response: httpx.Response) -> list[tuple[str, bool]]:
    return [(i["text"], i["is_checked"]) for i in response.json()["items"]]


async def _db_items(db_session: AsyncSession, note_id: str) -> list[tuple[str, bool, int]]:
    rows = await db_session.execute(
        text(
            "SELECT text, is_checked, sort_order FROM note_checklist_items "
            "WHERE note_id = :id ORDER BY sort_order"
        ),
        {"id": uuid.UUID(note_id)},
    )
    return [(r[0], r[1], r[2]) for r in rows]


def _keep(item: dict[str, Any], **change: Any) -> dict[str, Any]:
    return {"id": item["id"], "text": item["text"], "is_checked": item["is_checked"], **change}


# --- FR-023: add, edit, tick, move, delete -------------------------------------------


async def test_fr023_add_edit_delete_items(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, (bread, milk, eggs) = await _checklist(api_client, access, "نان", "شیر", "تخم‌مرغ")
    response = await _patch(
        api_client,
        access,
        note_id,
        '"1"',
        items=[_keep(bread, text=" نان سنگک "), {"text": "پنیر"}, _keep(eggs)],
    )
    assert response.status_code == 200, response.text
    assert response.headers["etag"] == '"2"'
    assert _shown(response) == [("نان سنگک", False), ("پنیر", False), ("تخم‌مرغ", False)]
    # Edited items keep their id; the new one gets one; milk is gone.
    ids = [i["id"] for i in response.json()["items"]]
    assert ids[0] == bread["id"] and ids[2] == eggs["id"] and milk["id"] not in ids
    assert await _db_items(db_session, note_id) == [
        ("نان سنگک", False, 0),
        ("پنیر", False, 1),
        ("تخم‌مرغ", False, 2),
    ]


async def test_fr023_ticked_items_go_to_the_bottom(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, (a, b, c) = await _checklist(api_client, access, "الف", "ب", "ج")
    response = await _patch(
        api_client, access, note_id, '"1"', items=[_keep(a, is_checked=True), _keep(b), _keep(c)]
    )
    assert _shown(response) == [("ب", False), ("ج", False), ("الف", True)]
    # The ticked item keeps its place in the list (sort_order 0).
    assert [i["sort_order"] for i in response.json()["items"]] == [1, 2, 0]


async def test_fr023_untick_returns_item_to_its_place(api_client, db_session):
    # Design document 4.3: unticking does not change sort_order, so the item
    # comes back where it was among the unchecked items.
    access = await _signed_in(api_client, db_session)
    note_id, (a, b, c) = await _checklist(api_client, access, "الف", "ب", "ج")
    ticked = await _patch(
        api_client, access, note_id, '"1"', items=[_keep(a), _keep(b, is_checked=True), _keep(c)]
    )
    by_order = sorted(ticked.json()["items"], key=lambda i: i["sort_order"])
    response = await _patch(
        api_client, access, note_id, '"2"', items=[_keep(i, is_checked=False) for i in by_order]
    )
    assert _shown(response) == [("الف", False), ("ب", False), ("ج", False)]


async def test_fr023_move_items(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, (a, b, c) = await _checklist(api_client, access, "الف", "ب", "ج")
    response = await _patch(
        api_client, access, note_id, '"1"', items=[_keep(c), _keep(a), _keep(b)]
    )
    assert _shown(response) == [("ج", False), ("الف", False), ("ب", False)]
    assert await _db_items(db_session, note_id) == [
        ("ج", False, 0),
        ("الف", False, 1),
        ("ب", False, 2),
    ]


async def test_fr023_untick_all_and_delete_ticked(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, (a, b, c) = await _checklist(api_client, access, "الف", "ب", "ج")
    await _patch(
        api_client,
        access,
        note_id,
        '"1"',
        items=[_keep(a, is_checked=True), _keep(b), _keep(c, is_checked=True)],
    )
    # "Untick all" is the same list with every tick cleared.
    untick_all = await _patch(
        api_client,
        access,
        note_id,
        '"2"',
        items=[_keep(a, is_checked=False), _keep(b), _keep(c, is_checked=False)],
    )
    assert _shown(untick_all) == [("الف", False), ("ب", False), ("ج", False)]
    await _patch(
        api_client,
        access,
        note_id,
        '"3"',
        items=[_keep(a, is_checked=True), _keep(b), _keep(c, is_checked=True)],
    )
    # "Delete ticked items" is the list without them.
    delete_ticked = await _patch(api_client, access, note_id, '"4"', items=[_keep(b)])
    assert _shown(delete_ticked) == [("ب", False)]
    assert delete_ticked.headers["etag"] == '"5"'


async def test_fr023_empty_items_are_dropped(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, (a,) = await _checklist(api_client, access, "الف")
    response = await _patch(
        api_client, access, note_id, '"1"', items=[{"text": "  "}, _keep(a), {"text": "\n"}]
    )
    assert _shown(response) == [("الف", False)]
    assert response.headers["etag"] == '"1"'  # nothing really changed


async def test_fr023_title_and_items_in_one_save(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, (a,) = await _checklist(api_client, access, "الف")
    response = await _patch(
        api_client, access, note_id, '"1"', title="خرید", items=[_keep(a), {"text": "ب"}]
    )
    assert response.json()["title"] == "خرید"
    assert response.headers["etag"] == '"2"'


async def test_fr023_items_only_on_checklist(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, content_html="<p>متن</p>")
    response = await _patch(api_client, access, note_id, '"1"', items=[{"text": "x"}])
    assert response.status_code == 422
    assert response.json()["code"] == "NOTE_TYPE_MISMATCH"


async def test_fr023_unknown_or_repeated_item_id(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, (a,) = await _checklist(api_client, access, "الف")
    other_id, (foreign,) = await _checklist(api_client, access, "دیگر")
    unknown = await _patch(api_client, access, note_id, '"1"', items=[_keep(foreign)])
    assert unknown.status_code == 422
    assert unknown.json()["code"] == "CHECKLIST_ITEM_NOT_FOUND"
    repeated = await _patch(api_client, access, note_id, '"1"', items=[_keep(a), _keep(a)])
    assert repeated.status_code == 422
    null_list = await _patch(api_client, access, note_id, '"1"', items=None)
    assert null_list.status_code == 422
    # Nothing was written to either note.
    assert await _db_items(db_session, note_id) == [("الف", False, 0)]
    assert await _db_items(db_session, other_id) == [("دیگر", False, 0)]


async def test_br011_removing_last_item_without_title(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, _ = await _checklist(api_client, access, "الف")
    response = await _patch(api_client, access, note_id, '"1"', items=[])
    assert response.status_code == 422
    assert response.json()["code"] == "NOTE_EMPTY"
    with_title = await _patch(api_client, access, note_id, '"1"', title="عنوان", items=[])
    assert with_title.status_code == 200
    assert with_title.json()["items"] == []


# --- BR-017: limits ----------------------------------------------------------------


async def test_br017_limits(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, _ = await _checklist(api_client, access, "الف")
    cases = [
        ([{"text": f"آیتم {n}"} for n in range(201)], "CHECKLIST_TOO_MANY_ITEMS"),
        ([{"text": "ب" * 501}], "CHECKLIST_ITEM_TOO_LONG"),
        ([{"text": "ج" * 500} for _ in range(41)], "CONTENT_TOO_LONG"),
    ]
    for items, code in cases:
        response = await _patch(api_client, access, note_id, '"1"', items=items)
        assert response.status_code == 422, code
        assert response.json()["code"] == code
    assert (await _row(db_session, note_id))["version"] == 1
    # Exactly at the limits is fine; empty items are not counted.
    at_limit = [{"text": "د" * 100} for _ in range(200)] + [{"text": " "}]
    ok = await _patch(api_client, access, note_id, '"1"', items=at_limit)
    assert ok.status_code == 200 and len(ok.json()["items"]) == 200


# --- SRS 4.6 matrix, BR-013 and BR-016 ---------------------------------------------


async def test_matrix_46_checklist(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, (a, b) = await _checklist(api_client, access, "الف", "ب")
    await _age(db_session, note_id)
    response = await _patch(
        api_client,
        access,
        note_id,
        '"1"',
        items=[_keep(a, is_checked=True), _keep(b)],
        first_save_in_session=True,
    )
    assert response.status_code == 200
    row = await _row(db_session, note_id)
    assert row["version"] == 2
    assert str(row["updated_at"]) != OLD_AS_READ
    # The snapshot is the list before the change, in display order.
    assert await _versions(db_session, note_id) == [
        {
            "title_snapshot": "",
            "note_type_snapshot": "CHECKLIST",
            "content_plain_snapshot": {
                "items": [{"text": "الف", "is_checked": False}, {"text": "ب", "is_checked": False}]
            },
        }
    ]


async def test_matrix_46_checklist_no_change_keeps_version(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, (a, b) = await _checklist(api_client, access, "الف", "ب")
    response = await _patch(api_client, access, note_id, '"1"', items=[_keep(a), _keep(b)])
    assert response.headers["etag"] == '"1"'
    assert await _versions(db_session, note_id) == []


async def test_br013_checklist_version_conflict(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, (a,) = await _checklist(api_client, access, "الف")
    await _patch(api_client, access, note_id, '"1"', items=[_keep(a, text="یک")])
    stale = await _patch(api_client, access, note_id, '"1"', items=[_keep(a, text="دو")])
    assert stale.status_code == 409
    assert stale.json() == {"code": "VERSION_CONFLICT", "detail": {"current_version": 2}}
    assert await _db_items(db_session, note_id) == [("یک", False, 0)]
    missing = await _patch(api_client, access, note_id, None, items=[_keep(a)])
    assert missing.status_code == 428


async def test_fr031_trashed_checklist_is_read_only(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, (a,) = await _checklist(api_client, access, "الف")
    await _patch(api_client, access, note_id, '"1"', finalize_empty_to_trash=True)
    response = await _patch(api_client, access, note_id, '"2"', items=[_keep(a, is_checked=True)])
    assert response.status_code == 409
    assert response.json()["code"] == "NOTE_IS_TRASHED"


async def test_nfr010_checklist_of_other_user(api_client, db_session):
    owner = await _signed_in(api_client, db_session)
    note_id, (a,) = await _checklist(api_client, owner, "خصوصی")
    other = await _signed_in(api_client, db_session, "+989120000002")
    response = await _patch(api_client, other, note_id, '"1"', items=[_keep(a, text="دزدی")])
    assert response.status_code == 404
    assert await _db_items(db_session, note_id) == [("خصوصی", False, 0)]


async def test_fr015_finalize_alone_with_items(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id, (a,) = await _checklist(api_client, access, "الف")
    response = await _patch(
        api_client, access, note_id, '"1"', items=[_keep(a)], finalize_empty_to_trash=True
    )
    assert response.status_code == 422
