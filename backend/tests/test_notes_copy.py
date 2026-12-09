"""Make a copy of a note (P6-T07).

FR-020, BR-015, NFR-010; design document 4.2, 4.3 and 4.7.
"""

import uuid
from pathlib import Path

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from tests.test_labels import _new_label
from tests.test_note_images import _get, _image_rows, _stored_files, _upload, storage_root
from tests.test_note_labels import _link
from tests.test_notes import _board, _headers, _row, _signed_in
from tests.test_notes_edit import OLD_AS_READ, _age, _new, _patch, _versions
from tests.test_notes_order import _pin, _set
from tests.test_profile_avatar import _image

pytestmark = pytest.mark.anyio

__all__ = ["storage_root"]  # the fixture, used by the tests below


async def _copy(client: httpx.AsyncClient, access: str, note_id: str) -> httpx.Response:
    return await client.post(f"/api/notes/{note_id}/copy", headers=_headers(access))


async def _items(db_session: AsyncSession, note_id: str) -> list[tuple[str, bool, int]]:
    result = await db_session.execute(
        text(
            "SELECT text, is_checked, sort_order FROM note_checklist_items "
            "WHERE note_id = :id ORDER BY sort_order"
        ),
        {"id": uuid.UUID(note_id)},
    )
    return [(r.text, r.is_checked, r.sort_order) for r in result]


# --- FR-020 -----------------------------------------------------------------------


async def test_fr020_copy_text_note(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    source = await _new(
        api_client, access, title="خرید", content_html="<h1>فهرست</h1><p>نان و <b>شیر</b></p>"
    )
    await api_client.post(
        f"/api/notes/{source}/color",
        json={"color_code": "MINT"},
        headers={**_headers(access), "If-Match": '"1"'},
    )
    response = await _copy(api_client, access, source)
    assert response.status_code == 201, response.text
    assert response.headers["etag"] == '"1"'
    copy = response.json()
    assert copy["id"] != source
    assert copy["note_type"] == "TEXT"
    assert copy["title"] == "خرید"
    assert copy["content_html"] == "<h1>فهرست</h1><p>نان و <b>شیر</b></p>"
    assert copy["color_code"] == "MINT"
    assert (copy["status"], copy["is_pinned"], copy["version"]) == ("ACTIVE", False, 1)
    row = await _row(db_session, copy["id"])
    assert row["content_plain_text"] == (await _row(db_session, source))["content_plain_text"]


async def test_fr020_copy_checklist_keeps_ticks_and_order(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    source = await _new(
        api_client,
        access,
        note_type="CHECKLIST",
        title="کارها",
        items=[{"text": "یک"}, {"text": "دو", "is_checked": True}, {"text": "سه"}],
    )
    copy = (await _copy(api_client, access, source)).json()
    assert [(i["text"], i["is_checked"]) for i in copy["items"]] == [
        ("یک", False),
        ("سه", False),
        ("دو", True),
    ]
    assert await _items(db_session, copy["id"]) == await _items(db_session, source)
    source_ids = {i["id"] for i in (await _board(api_client, access))["others"][1]["items"]}
    assert source_ids.isdisjoint({i["id"] for i in copy["items"]})


async def test_fr020_copy_goes_on_top_of_others(api_client, db_session, storage_root):
    # Even from a pinned or archived note: ACTIVE, not pinned, top of Others.
    access = await _signed_in(api_client, db_session)
    pinned = await _new(api_client, access, title="pinned")
    other = await _new(api_client, access, title="other")
    archived = await _new(api_client, access, title="archived")
    await _pin(api_client, access, pinned, 1)
    await _set(db_session, archived, status="ARCHIVED")
    from_pinned = (await _copy(api_client, access, pinned)).json()
    from_archived = (await _copy(api_client, access, archived)).json()
    assert (from_pinned["is_pinned"], from_archived["status"]) == (False, "ACTIVE")
    board = await _board(api_client, access)
    assert [n["id"] for n in board["pinned"]] == [pinned]
    assert [n["id"] for n in board["others"]] == [from_archived["id"], from_pinned["id"], other]


async def test_fr020_copy_labels(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    source = await _new(api_client, access, title="a")
    label_id = await _new_label(api_client, access, "کار")
    await _link(api_client, access, source, label_id)
    copy = (await _copy(api_client, access, source)).json()
    assert copy["labels"] == [{"id": label_id, "name": "کار"}]
    # The copy's links are its own.
    await _link(api_client, access, copy["id"], label_id, linked=False)
    note = (await api_client.get(f"/api/notes/{source}", headers=_headers(access))).json()
    assert note["labels"] == [{"id": label_id, "name": "کار"}]


async def test_fr020_images_are_independent_files(api_client, db_session, storage_root: Path):
    access = await _signed_in(api_client, db_session)
    source = await _new(api_client, access, title="عکس")
    jpeg, png = _image("JPEG", (12, 12)), _image("PNG", (10, 10))
    await _upload(api_client, access, source, '"1"', jpeg)
    await db_session.execute(
        text("UPDATE note_images SET created_at = now() - interval '1 minute'")
    )
    await _upload(api_client, access, source, '"2"', png, "b.png", "image/png")
    response = await _copy(api_client, access, source)
    assert response.status_code == 201, response.text
    copy = response.json()
    assert [i["mime_type"] for i in copy["images"]] == ["image/jpeg", "image/png"]
    source_rows = await _image_rows(db_session, source)
    copy_rows = await _image_rows(db_session, copy["id"])
    assert {r["file_url"] for r in source_rows}.isdisjoint({r["file_url"] for r in copy_rows})
    assert [(storage_root / r["file_url"]).read_bytes() for r in copy_rows] == [jpeg, png]
    assert len(_stored_files(storage_root)) == 4
    image = await _get(api_client, access, copy["id"], copy["images"][0]["id"])
    assert (image.status_code, image.content) == (200, jpeg)
    # Deleting the copy's image leaves the original's file alone.
    deleted = await api_client.delete(
        f"/api/notes/{copy['id']}/images/{copy['images'][0]['id']}",
        headers={**_headers(access), "If-Match": '"1"'},
    )
    assert deleted.status_code == 200, deleted.text
    assert all((storage_root / r["file_url"]).exists() for r in source_rows)


async def test_fr020_image_only_note(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    created = await api_client.post(
        "/api/notes",
        files={"file": ("a.jpg", _image("JPEG", (20, 20)), "image/jpeg")},
        headers=_headers(access),
    )
    copy = await _copy(api_client, access, created.json()["id"])
    assert copy.status_code == 201, copy.text
    assert len(copy.json()["images"]) == 1


async def test_fr020_failed_copy_removes_files(api_client, db_session, storage_root, monkeypatch):
    access = await _signed_in(api_client, db_session)
    source = await _new(api_client, access, title="a")
    await _upload(api_client, access, source, '"1"', _image("JPEG", (12, 12)))

    async def fail(*args: object, **kwargs: object) -> int:
        raise AppError(503, "DATABASE_UNAVAILABLE")

    monkeypatch.setattr("app.services.copy_note.top_of_section", fail)
    response = await _copy(api_client, access, source)
    assert response.status_code == 503
    assert len(_stored_files(storage_root)) == 1
    count = await db_session.execute(text("SELECT count(*) FROM notes"))
    assert count.scalar_one() == 1


async def test_fr020_trashed_note_cannot_be_copied(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    source = await _new(api_client, access, title="a")
    await _patch(api_client, access, source, '"1"', finalize_empty_to_trash=True)
    response = await _copy(api_client, access, source)
    assert response.status_code == 409
    assert response.json()["code"] == "NOTE_IS_TRASHED"


async def test_fr020_original_unchanged(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    source = await _new(api_client, access, title="a")
    await _age(db_session, source)
    await _copy(api_client, access, source)
    row = await _row(db_session, source)
    assert (row["version"], str(row["updated_at"])) == (1, OLD_AS_READ)


# --- BR-015 -------------------------------------------------------------------------


async def test_br015_no_history_and_new_timestamps(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    source = await _new(api_client, access, title="a")
    await _patch(api_client, access, source, '"1"', title="b", first_save_in_session=True)
    assert len(await _versions(db_session, source)) == 1
    await db_session.execute(
        text(
            "UPDATE notes SET created_at = '2026-01-01', updated_at = '2026-01-01' WHERE id = :id"
        ),
        {"id": uuid.UUID(source)},
    )
    copy = (await _copy(api_client, access, source)).json()
    assert await _versions(db_session, copy["id"]) == []
    history = await api_client.get(f"/api/notes/{copy['id']}/versions", headers=_headers(access))
    assert history.json() == []
    row = await _row(db_session, copy["id"])
    assert str(row["created_at"]) != OLD_AS_READ
    assert str(row["updated_at"]) != OLD_AS_READ
    assert (row["version"], row["previous_status"], row["trashed_at"]) == (1, None, None)


# --- NFR-010 ------------------------------------------------------------------------


async def test_nfr010_copy_other_users_note(api_client, db_session, storage_root):
    owner = await _signed_in(api_client, db_session)
    source = await _new(api_client, owner, title="a")
    other = await _signed_in(api_client, db_session, phone="+989121111111")
    response = await _copy(api_client, other, source)
    assert response.status_code == 404
    assert response.json()["code"] == "NOTE_NOT_FOUND"
    missing = await _copy(api_client, owner, str(uuid.uuid4()))
    assert missing.status_code == 404
