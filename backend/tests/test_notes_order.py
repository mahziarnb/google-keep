"""Pin, unpin and manual card order (P5-T05).

FR-021, FR-030, BR-013, BR-023, BR-024, UC-006 step 1; SRS 4.6; design
document 4.1 and 4.2.
"""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.board import SORT_LIMIT, STEP
from tests.test_notes import _board, _headers, _row, _signed_in
from tests.test_notes_edit import OLD_AS_READ, _age, _new, _patch, _versions

pytestmark = pytest.mark.anyio


async def _pin(
    client: httpx.AsyncClient, access: str, note_id: str, version: int, *, pinned: bool = True
) -> httpx.Response:
    headers = {**_headers(access), "If-Match": f'"{version}"'}
    action = "pin" if pinned else "unpin"
    return await client.post(f"/api/notes/{note_id}/{action}", headers=headers)


async def _move(
    client: httpx.AsyncClient, access: str, note_id: str, previous_id: str | None
) -> httpx.Response:
    return await client.post(
        f"/api/notes/{note_id}/move", json={"previous_id": previous_id}, headers=_headers(access)
    )


async def _set(db_session: AsyncSession, note_id: str, **values: Any) -> None:
    assignments = ", ".join(f"{k} = :{k}" for k in values)
    await db_session.execute(
        text(f"UPDATE notes SET {assignments} WHERE id = :id"),
        {**values, "id": uuid.UUID(note_id)},
    )


def _ids(section: list[dict[str, Any]]) -> list[str]:
    return [n["id"] for n in section]


# --- FR-030: pin and unpin -------------------------------------------------------


async def test_fr030_pin_unpin(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    pinned = await _pin(api_client, access, a, 1)
    assert pinned.status_code == 200, pinned.text
    assert pinned.json()["is_pinned"] is True
    assert pinned.headers["etag"] == '"2"'
    board = await _board(api_client, access)
    assert (_ids(board["pinned"]), _ids(board["others"])) == ([a], [b])
    unpinned = await _pin(api_client, access, a, 2, pinned=False)
    assert unpinned.json()["is_pinned"] is False
    assert unpinned.headers["etag"] == '"3"'


async def test_fr030_pin_needs_if_match(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    response = await api_client.post(f"/api/notes/{a}/pin", headers=_headers(access))
    assert response.status_code == 428
    stale = await _pin(api_client, access, a, 5)
    assert stale.status_code == 409
    assert stale.json()["detail"] == {"current_version": 1}


async def test_fr030_same_state_changes_nothing(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    assert (await _pin(api_client, access, a, 1, pinned=False)).headers["etag"] == '"1"'
    await _pin(api_client, access, a, 1)
    assert (await _pin(api_client, access, a, 2)).headers["etag"] == '"2"'


async def test_fr030_trashed_note_cannot_be_pinned(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _patch(api_client, access, a, '"1"', finalize_empty_to_trash=True)
    response = await _pin(api_client, access, a, 2)
    assert response.status_code == 409
    assert response.json()["code"] == "NOTE_IS_TRASHED"


async def test_matrix_46_pin_unpin(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _age(db_session, a)
    await _pin(api_client, access, a, 1, pinned=True)
    await _pin(api_client, access, a, 2, pinned=False)
    row = await _row(db_session, a)
    assert row["version"] == 3
    assert str(row["updated_at"]) == OLD_AS_READ
    assert await _versions(db_session, a) == []


async def test_br024_pin_archived_note_becomes_active(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _set(db_session, a, status="ARCHIVED")
    response = await _pin(api_client, access, a, 1)
    assert response.json()["status"] == "ACTIVE"
    assert response.json()["is_pinned"] is True
    assert _ids((await _board(api_client, access))["pinned"]) == [a]


async def test_br024_pin_goes_on_top_of_pinned(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    await _pin(api_client, access, b, 1)
    await _pin(api_client, access, a, 1)
    assert _ids((await _board(api_client, access))["pinned"]) == [a, b]


async def test_uc006_unpin_to_top(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _pin(api_client, access, a, 1)
    b = await _new(api_client, access, title="b")
    c = await _new(api_client, access, title="c")
    await _age(db_session, a)
    await _pin(api_client, access, a, 2, pinned=False)
    assert _ids((await _board(api_client, access))["others"]) == [a, c, b]
    assert str((await _row(db_session, a))["updated_at"]) == OLD_AS_READ


async def test_br024_other_users_note(api_client, db_session):
    owner = await _signed_in(api_client, db_session)
    a = await _new(api_client, owner, title="a")
    other = await _signed_in(api_client, db_session, "+989120000002")
    assert (await _pin(api_client, other, a, 1)).status_code == 404
    assert (await _move(api_client, other, a, None)).status_code == 404


# --- FR-021: manual order ----------------------------------------------------------


async def test_fr021_reorder(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    c = await _new(api_client, access, title="c")
    assert _ids((await _board(api_client, access))["others"]) == [c, b, a]
    # a to the front, then c after b, then b to the end.
    assert (await _move(api_client, access, a, None)).status_code == 200
    assert _ids((await _board(api_client, access))["others"]) == [a, c, b]
    await _move(api_client, access, c, b)
    assert _ids((await _board(api_client, access))["others"]) == [a, b, c]
    await _move(api_client, access, b, c)
    assert _ids((await _board(api_client, access))["others"]) == [a, c, b]


async def test_matrix_46_sort_order(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    await _age(db_session, a)
    response = await _move(api_client, access, a, None)
    assert response.headers["etag"] == '"1"'
    row = await _row(db_session, a)
    assert row["version"] == 1
    assert str(row["updated_at"]) == OLD_AS_READ
    assert await _versions(db_session, a) == []
    assert _ids((await _board(api_client, access))["others"]) == [a, b]


async def test_fr021_no_move_across_sections(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    await _pin(api_client, access, a, 1)
    response = await _move(api_client, access, b, a)
    assert response.status_code == 422
    assert response.json()["code"] == "MOVE_ACROSS_SECTIONS"


async def test_fr021_archive_and_trash_have_no_manual_order(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    await _set(db_session, a, status="ARCHIVED")
    archived = await _move(api_client, access, a, None)
    assert archived.status_code == 422
    assert archived.json()["code"] == "MOVE_NOT_ALLOWED"
    await _patch(api_client, access, b, '"1"', finalize_empty_to_trash=True)
    trashed = await _move(api_client, access, b, None)
    assert trashed.json()["code"] == "NOTE_IS_TRASHED"


async def test_fr021_move_after_itself(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    response = await _move(api_client, access, a, a)
    assert response.json()["code"] == "MOVE_NOT_ALLOWED"


async def test_fr021_renumber_when_no_room(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    c = await _new(api_client, access, title="c")
    # b and a are neighbours with no integer between them.
    await _set(db_session, b, sort_order=501)
    await _set(db_session, a, sort_order=500)
    await _age(db_session, a)
    await _move(api_client, access, c, b)
    assert _ids((await _board(api_client, access))["others"]) == [b, c, a]
    orders = [(await _row(db_session, n))["sort_order"] for n in (a, c, b)]
    assert orders[0] < orders[1] < orders[2]
    assert orders[0] == STEP  # renumbered from the bottom
    assert str((await _row(db_session, a))["updated_at"]) == OLD_AS_READ


async def test_fr021_move_to_end_near_lower_limit(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    await _set(db_session, a, sort_order=-SORT_LIMIT + 10)
    await _move(api_client, access, b, a)
    assert _ids((await _board(api_client, access))["others"]) == [a, b]
