"""Trash: move, restore, permanent delete, empty (P7-T03).

FR-031, BR-013, BR-023, BR-024, BR-025, UC-006, NFR-010; SRS 4.6; design
document 4.3 and 5.3; decision A-41.
"""

import uuid
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.storage import LocalDiskStorage
from tests.test_labels import _new_label
from tests.test_note_images import _stored_files, _upload
from tests.test_note_labels import _link
from tests.test_notes import _board, _headers, _row, _signed_in
from tests.test_notes_archive import _archive, _archived
from tests.test_notes_color import _color
from tests.test_notes_edit import OLD_AS_READ, _age, _new, _patch, _versions
from tests.test_notes_order import _ids, _pin
from tests.test_profile_avatar import _image

pytestmark = pytest.mark.anyio


@pytest.fixture
def files(api_app, tmp_path: Path) -> Path:
    """Stored files go to a temporary folder (CI cannot write the default root)."""
    api_app.state.storage = LocalDiskStorage(tmp_path)
    return tmp_path


async def _trash(
    client: httpx.AsyncClient, access: str, note_id: str, version: int
) -> httpx.Response:
    headers = {**_headers(access), "If-Match": f'"{version}"'}
    return await client.post(f"/api/notes/{note_id}/trash", headers=headers)


async def _restore(
    client: httpx.AsyncClient, access: str, note_id: str, version: int
) -> httpx.Response:
    headers = {**_headers(access), "If-Match": f'"{version}"'}
    return await client.post(f"/api/notes/{note_id}/restore", headers=headers)


async def _delete(client: httpx.AsyncClient, access: str, note_id: str) -> httpx.Response:
    return await client.delete(f"/api/notes/{note_id}", headers=_headers(access))


async def _trash_list(client: httpx.AsyncClient, access: str) -> list[dict[str, Any]]:
    response = await client.get("/api/trash", headers=_headers(access))
    assert response.status_code == 200, response.text
    notes: list[dict[str, Any]] = response.json()["notes"]
    return notes


async def _trashed_days_ago(db_session: AsyncSession, note_id: str, hours: float) -> None:
    await db_session.execute(
        text("UPDATE notes SET trashed_at = now() - make_interval(secs => :s) WHERE id = :id"),
        {"s": hours * 3600, "id": uuid.UUID(note_id)},
    )


async def _exists(db_session: AsyncSession, note_id: str) -> bool:
    result = await db_session.execute(
        text("SELECT count(*) FROM notes WHERE id = :id"), {"id": uuid.UUID(note_id)}
    )
    return bool(result.scalar_one())


# --- FR-031 step 1: move to trash ---------------------------------------------------------


async def test_fr031_move_to_trash(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    await _pin(api_client, access, a, 1)
    response = await _trash(api_client, access, a, 2)
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["status"], body["is_pinned"]) == ("TRASHED", False)
    assert body["trashed_at"] is not None
    assert response.headers["etag"] == '"3"'
    row = await _row(db_session, a)
    assert row["previous_status"] == "ACTIVE"
    board = await _board(api_client, access)
    assert (_ids(board["pinned"]), _ids(board["others"])) == ([], [b])


async def test_fr031_trash_needs_if_match_and_checks_the_version(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    response = await api_client.post(f"/api/notes/{a}/trash", headers=_headers(access))
    assert response.status_code == 428
    stale = await _trash(api_client, access, a, 7)
    assert stale.status_code == 409
    assert stale.json()["detail"] == {"current_version": 1}
    assert (await _row(db_session, a))["status"] == "ACTIVE"


async def test_fr031_trash_twice_changes_nothing(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _trash(api_client, access, a, 1)
    again = await _trash(api_client, access, a, 2)
    assert again.status_code == 200
    assert again.headers["etag"] == '"2"'


async def test_fr031_trashed_note_is_read_only(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _trash(api_client, access, a, 1)
    edit = await _patch(api_client, access, a, '"2"', title="b")
    assert edit.status_code == 409
    assert edit.json()["code"] == "NOTE_IS_TRASHED"
    for response in (
        await _archive(api_client, access, a, 2),
        await _pin(api_client, access, a, 2),
        await _color(api_client, access, a, 2, "STORM"),
    ):
        assert response.status_code == 409
        assert response.json()["code"] == "NOTE_IS_TRASHED"
    # Reading is still allowed.
    read = await api_client.get(f"/api/notes/{a}", headers=_headers(access))
    assert read.status_code == 200
    assert read.json()["title"] == "a"


# --- FR-031 step 2 / BR-025: restore -------------------------------------------------------


async def test_fr031_restore_active_note_to_top_of_others(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _pin(api_client, access, a, 1)
    b = await _new(api_client, access, title="b")
    await _trash(api_client, access, a, 2)
    response = await _restore(api_client, access, a, 3)
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["status"], body["is_pinned"], body["trashed_at"]) == ("ACTIVE", False, None)
    assert response.headers["etag"] == '"4"'
    row = await _row(db_session, a)
    assert row["previous_status"] is None
    board = await _board(api_client, access)
    assert (_ids(board["pinned"]), _ids(board["others"])) == ([], [a, b])


async def test_uc006_restore_archived(api_client, db_session):
    """UC-006 steps 2 and 3: an archived note comes back ARCHIVED and unpinned."""
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    older = await _new(api_client, access, title="older")
    await _archive(api_client, access, a, 1)
    await _archive(api_client, access, older, 1)
    await _trash(api_client, access, a, 2)
    assert (await _row(db_session, a))["previous_status"] == "ARCHIVED"
    response = await _restore(api_client, access, a, 3)
    assert (response.json()["status"], response.json()["is_pinned"]) == ("ARCHIVED", False)
    assert await _archived(api_client, access) == [a, older]


async def test_br025_restore_keeps_content_colour_and_labels(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    label = await _new_label(api_client, access, "کار")
    a = await _new(api_client, access, title="t", content_html="<p>متن <b>پررنگ</b></p>")
    await _color(api_client, access, a, 1, "STORM")
    await _link(api_client, access, a, label)
    before = (await api_client.get(f"/api/notes/{a}", headers=_headers(access))).json()
    await _trash(api_client, access, a, 2)
    after = (await _restore(api_client, access, a, 3)).json()
    for key in ("title", "content_html", "color_code", "labels", "items", "images"):
        assert after[key] == before[key], key


async def test_br025_restore_after_7_days_is_410(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _trash(api_client, access, a, 1)
    await _trashed_days_ago(db_session, a, 168)
    response = await _restore(api_client, access, a, 2)
    assert response.status_code == 410
    assert response.json()["code"] == "NOTE_EXPIRED"
    assert (await _row(db_session, a))["status"] == "TRASHED"


async def test_br025_restore_just_before_7_days(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _trash(api_client, access, a, 1)
    await _trashed_days_ago(db_session, a, 167.9)
    response = await _restore(api_client, access, a, 2)
    assert response.status_code == 200, response.text


async def test_fr031_restore_checks_the_version(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _trash(api_client, access, a, 1)
    stale = await _restore(api_client, access, a, 1)
    assert stale.status_code == 409
    assert stale.json()["code"] == "VERSION_CONFLICT"


async def test_fr031_restore_of_a_note_outside_the_trash_changes_nothing(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    response = await _restore(api_client, access, a, 1)
    assert response.status_code == 200
    assert response.headers["etag"] == '"1"'


# --- BR-013 / BR-023: matrix 4.6 -----------------------------------------------------------


async def test_matrix_46_trash(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _age(db_session, a)
    await _trash(api_client, access, a, 1)
    await _restore(api_client, access, a, 2)
    row = await _row(db_session, a)
    assert row["version"] == 3
    assert str(row["updated_at"]) == OLD_AS_READ
    assert await _versions(db_session, a) == []


# --- Trash list -----------------------------------------------------------------------------


async def test_fr031_trash_list_latest_first(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    active = await _new(api_client, access, title="active")
    await _trash(api_client, access, a, 1)
    await _trash(api_client, access, b, 1)
    await _trashed_days_ago(db_session, a, 2)
    await _trashed_days_ago(db_session, b, 1)
    notes = await _trash_list(api_client, access)
    assert [n["id"] for n in notes] == [b, a]
    assert all(n["trashed_at"] for n in notes)
    assert active not in [n["id"] for n in notes]


# --- FR-031 step 3: permanent delete and empty trash ----------------------------------------


async def test_fr031_delete_forever_removes_everything(api_client, db_session, files):
    access = await _signed_in(api_client, db_session)
    label = await _new_label(api_client, access, "کار")
    a = await _new(api_client, access, title="a")
    await _upload(api_client, access, a, '"1"', _image("PNG", (8, 8)))
    await _link(api_client, access, a, label)
    await _patch(api_client, access, a, '"2"', title="b", first_save_in_session=True)
    assert len(_stored_files(files)) == 1
    await _trash(api_client, access, a, 3)
    response = await _delete(api_client, access, a)
    assert response.status_code == 204, response.text
    assert not await _exists(db_session, a)
    for table in ("note_images", "note_labels", "note_versions", "note_checklist_items"):
        result = await db_session.execute(
            text(f"SELECT count(*) FROM {table} WHERE note_id = :id"), {"id": uuid.UUID(a)}
        )
        assert result.scalar_one() == 0, table
    assert _stored_files(files) == []
    # The label itself stays.
    assert (await api_client.get("/api/labels", headers=_headers(access))).json()


async def test_fr031_delete_forever_needs_the_trash(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    response = await _delete(api_client, access, a)
    assert response.status_code == 409
    assert response.json()["code"] == "NOTE_NOT_TRASHED"
    assert await _exists(db_session, a)
    missing = await _delete(api_client, access, str(uuid.uuid4()))
    assert missing.status_code == 404


async def test_fr031_file_delete_failure_keeps_the_row_deleted(api_client, db_session, files: Path):
    """Row first, then files (design document 5.3): a lost file is only logged."""
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    await _upload(api_client, access, a, '"1"', _image("PNG", (8, 8)))
    await _trash(api_client, access, a, 2)
    for path in _stored_files(files):
        path.unlink()  # deleting a missing file counts as done
    assert (await _delete(api_client, access, a)).status_code == 204
    assert not await _exists(db_session, a)


async def test_fr031_empty_trash(api_client, db_session, files):
    access = await _signed_in(api_client, db_session)
    a = await _new(api_client, access, title="a")
    b = await _new(api_client, access, title="b")
    keep = await _new(api_client, access, title="keep")
    await _upload(api_client, access, b, '"1"', _image("PNG", (8, 8)))
    await _trash(api_client, access, a, 1)
    await _trash(api_client, access, b, 2)
    response = await api_client.delete("/api/trash", headers=_headers(access))
    assert response.status_code == 200, response.text
    assert response.json() == {"deleted": 2}
    assert not await _exists(db_session, a) and not await _exists(db_session, b)
    assert await _exists(db_session, keep)
    assert _stored_files(files) == []
    assert await _trash_list(api_client, access) == []
    again = await api_client.delete("/api/trash", headers=_headers(access))
    assert again.json() == {"deleted": 0}


# --- NFR-010 -------------------------------------------------------------------------------


async def test_nfr010_trash_is_per_user(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    other = await _signed_in(api_client, db_session, "+989120000002")
    theirs = await _new(api_client, other, title="راز")
    assert (await _trash(api_client, access, theirs, 1)).status_code == 404
    await _trash(api_client, other, theirs, 1)
    assert (await _restore(api_client, access, theirs, 2)).status_code == 404
    assert (await _delete(api_client, access, theirs)).status_code == 404
    assert await _trash_list(api_client, access) == []
    emptied = await api_client.delete("/api/trash", headers=_headers(access))
    assert emptied.json() == {"deleted": 0}
    assert await _exists(db_session, theirs)


async def test_fr031_trash_endpoints_need_a_session(api_client):
    origin = {"Origin": _headers("x")["Origin"]}
    assert (await api_client.get("/api/trash", headers=origin)).status_code == 401
    assert (await api_client.delete("/api/trash", headers=origin)).status_code == 401
