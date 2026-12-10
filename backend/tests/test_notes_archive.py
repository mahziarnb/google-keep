"""Archive and unarchive (P7-T02).

FR-030, BR-013, BR-023, BR-024, UC-006 steps 1 to 3, NFR-010; SRS 4.6; design
document 4.1 and 4.2.
"""

import httpx
import pytest

from tests.test_notes import _board, _headers, _row, _signed_in
from tests.test_notes_edit import OLD_AS_READ, _age, _new, _patch, _versions
from tests.test_notes_order import _ids, _pin, _set

pytestmark = pytest.mark.anyio


async def _archive(
    client: httpx.AsyncClient, access: str, note_id: str, version: int, *, archived: bool = True
) -> httpx.Response:
    headers = {**_headers(access), "If-Match": f'"{version}"'}
    action = "archive" if archived else "unarchive"
    return await client.post(f"/api/notes/{note_id}/{action}", headers=headers)


# --- FR-030: archive and unarchive ---------------------------------------------------------


async def test_fr030_archive_hides_the_note_from_the_board(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    response = await _archive(api_client, access, a, 1)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "ARCHIVED"
    assert response.json()["is_pinned"] is False
    assert response.headers["etag"] == '"2"'
    board = await _board(api_client, access)
    assert (_ids(board["pinned"]), _ids(board["others"])) == ([], [b])


async def test_fr030_unarchive_goes_on_top_of_others(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    await _archive(api_client, access, a, 1)
    response = await _archive(api_client, access, a, 2, archived=False)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "ACTIVE"
    assert response.json()["is_pinned"] is False
    assert response.headers["etag"] == '"3"'
    assert _ids((await _board(api_client, access))["others"]) == [a, b]


async def test_fr030_archive_needs_if_match_and_checks_the_version(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    response = await api_client.post(f"/api/notes/{a}/archive", headers=_headers(access))
    assert response.status_code == 428
    stale = await _archive(api_client, access, a, 5)
    assert stale.status_code == 409
    assert stale.json()["detail"] == {"current_version": 1}
    assert (await _row(db_session, a))["status"] == "ACTIVE"


async def test_fr030_same_state_changes_nothing(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    # Unarchive of an active note and archive of an archived one are no-ops.
    assert (await _archive(api_client, access, a, 1, archived=False)).headers["etag"] == '"1"'
    await _archive(api_client, access, a, 1)
    assert (await _archive(api_client, access, a, 2)).headers["etag"] == '"2"'


async def test_fr030_trashed_note_cannot_be_archived(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _patch(api_client, access, a, '"1"', finalize_empty_to_trash=True)
    for archived in (True, False):
        response = await _archive(api_client, access, a, 2, archived=archived)
        assert response.status_code == 409
        assert response.json()["code"] == "NOTE_IS_TRASHED"


async def test_fr030_archive_lands_on_top_of_the_archive(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    await _archive(api_client, access, a, 1)
    await _archive(api_client, access, b, 1)
    assert (await _row(db_session, b))["sort_order"] > (await _row(db_session, a))["sort_order"]


# --- FR-030: the archive list -------------------------------------------------------------


async def _archived(client: httpx.AsyncClient, access: str) -> list[str]:
    response = await client.get("/api/notes/archived", headers=_headers(access))
    assert response.status_code == 200, response.text
    return [n["id"] for n in response.json()["notes"]]


async def test_fr030_archive_list_latest_archived_first(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    c = await _new(api_client, access, title="c")
    active = await _new(api_client, access, title="active")
    trashed = await _new(api_client, access, title="trashed")
    for note_id in (b, a, c):
        await _archive(api_client, access, note_id, 1)
    await _patch(api_client, access, trashed, '"1"', finalize_empty_to_trash=True)
    found = await _archived(api_client, access)
    assert found == [c, a, b]
    assert active not in found and trashed not in found
    # Unarchive takes it out; archiving again puts it back on top.
    await _archive(api_client, access, a, 2, archived=False)
    assert await _archived(api_client, access) == [c, b]
    await _archive(api_client, access, a, 3)
    assert await _archived(api_client, access) == [a, c, b]


async def test_fr030_archive_list_ignores_updated_at(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    await _archive(api_client, access, a, 1)
    await _archive(api_client, access, b, 1)
    await _age(db_session, b)
    await _set(db_session, a, title="a2")
    assert await _archived(api_client, access) == [b, a]


async def test_nfr010_archive_list_is_per_user(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    other = await _signed_in(api_client, db_session, "+989120000002")
    theirs = await _new(api_client, other, title="راز")
    await _archive(api_client, other, theirs, 1)
    assert await _archived(api_client, access) == []
    assert await _archived(api_client, other) == [theirs]


async def test_fr030_archive_list_needs_a_session(api_client):
    response = await api_client.get(
        "/api/notes/archived", headers={"Origin": _headers("x")["Origin"]}
    )
    assert response.status_code == 401


# --- BR-024 / UC-006 -----------------------------------------------------------------------


async def test_br024_archive_unpins_the_note(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _pin(api_client, access, a, 1)
    response = await _archive(api_client, access, a, 2)
    assert response.json()["status"] == "ARCHIVED"
    assert response.json()["is_pinned"] is False
    assert (await _board(api_client, access))["pinned"] == []


async def test_uc006_archive_unpins(api_client, db_session):
    """UC-006 steps 1 and 2: unpin, then archive; the note stays unpinned in the archive."""
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _pin(api_client, access, a, 1)
    await _pin(api_client, access, a, 2, pinned=False)
    await _archive(api_client, access, a, 3)
    row = await _row(db_session, a)
    assert (row["status"], row["is_pinned"], row["version"]) == ("ARCHIVED", False, 4)


async def test_br024_pin_archived(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _archive(api_client, access, a, 1)
    response = await _pin(api_client, access, a, 2)
    assert response.json()["status"] == "ACTIVE"
    assert response.json()["is_pinned"] is True
    assert _ids((await _board(api_client, access))["pinned"]) == [a]


# --- BR-013 / BR-023: matrix 4.6 -----------------------------------------------------------


async def test_matrix_46_archive(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _age(db_session, a)
    await _archive(api_client, access, a, 1)
    await _archive(api_client, access, a, 2, archived=False)
    row = await _row(db_session, a)
    assert row["version"] == 3
    assert str(row["updated_at"]) == OLD_AS_READ
    assert await _versions(db_session, a) == []


# --- NFR-010 -------------------------------------------------------------------------------


async def test_nfr010_archive_other_users_note_is_404(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    other = await _signed_in(api_client, db_session, "+989120000002")
    theirs = await _new(api_client, other, title="راز")
    response = await _archive(api_client, access, theirs, 1)
    assert response.status_code == 404
    assert response.json()["code"] == "NOTE_NOT_FOUND"
    assert (await _row(db_session, theirs))["status"] == "ACTIVE"
