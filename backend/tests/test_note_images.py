"""Note images (P6-T03): FR-025, BR-011, BR-013, BR-018, FR-031, NFR-005, NFR-010, SRS 4.6.

Design document 4.7 and 4.10; files only through authenticated endpoints (ADR-003).
"""

import os
import uuid
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.body_limit import FILE_LIMIT_BYTES
from app.storage import LocalDiskStorage
from tests.test_notes import _headers, _row, _signed_in
from tests.test_notes_edit import OLD_AS_READ, _age, _new, _patch, _versions
from tests.test_profile_avatar import _image

pytestmark = pytest.mark.anyio


@pytest.fixture
def storage_root(api_app, tmp_path: Path) -> Path:
    api_app.state.storage = LocalDiskStorage(tmp_path)
    return tmp_path


def _stored_files(root: Path) -> list[Path]:
    notes = root / "notes"
    return sorted(notes.iterdir()) if notes.exists() else []


def _padded_jpeg(size: int) -> bytes:
    """A real JPEG padded with trailing bytes to the given size."""
    data = _image("JPEG", (16, 16))
    return data + b"\0" * (size - len(data))


async def _upload(
    client: httpx.AsyncClient,
    access: str,
    note_id: str,
    if_match: str | None,
    data: bytes,
    name: str = "photo.jpg",
    ctype: str = "image/jpeg",
) -> httpx.Response:
    headers = _headers(access)
    if if_match is not None:
        headers["If-Match"] = if_match
    return await client.post(
        f"/api/notes/{note_id}/images", files={"file": (name, data, ctype)}, headers=headers
    )


async def _delete(
    client: httpx.AsyncClient, access: str, note_id: str, image_id: str, if_match: str
) -> httpx.Response:
    headers = {**_headers(access), "If-Match": if_match}
    return await client.delete(f"/api/notes/{note_id}/images/{image_id}", headers=headers)


async def _get(
    client: httpx.AsyncClient, access: str, note_id: str, image_id: str
) -> httpx.Response:
    return await client.get(f"/api/notes/{note_id}/images/{image_id}", headers=_headers(access))


async def _image_rows(db_session: AsyncSession, note_id: str) -> list[dict[str, Any]]:
    result = await db_session.execute(
        text(
            "SELECT id, file_url, mime_type, file_size_bytes FROM note_images "
            "WHERE note_id = :id ORDER BY created_at, id"
        ),
        {"id": uuid.UUID(note_id)},
    )
    return [dict(r) for r in result.mappings()]


# --- FR-025: add, view, remove -------------------------------------------------------


@pytest.mark.parametrize(
    ("fmt", "mime", "ext"),
    [("JPEG", "image/jpeg", "jpg"), ("PNG", "image/png", "png"), ("WEBP", "image/webp", "webp")],
)
async def test_fr025_add_image_formats(api_client, db_session, storage_root, fmt, mime, ext):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="سفر")
    data = _image(fmt, (40, 30))
    # The client's name and type are ignored: the bytes decide (design document 4.10).
    response = await _upload(api_client, access, note_id, '"1"', data, "x.bin", "text/plain")
    assert response.status_code == 200, response.text
    images = response.json()["images"]
    assert [(i["mime_type"], i["size_bytes"]) for i in images] == [(mime, len(data))]
    (row,) = await _image_rows(db_session, note_id)
    # Only a relative key is stored (ADR-005), and the file is the upload, unchanged.
    assert row["file_url"].startswith("notes/") and row["file_url"].endswith(f".{ext}")
    assert (storage_root / row["file_url"]).read_bytes() == data
    served = await _get(api_client, access, note_id, images[0]["id"])
    assert served.status_code == 200
    assert served.content == data
    assert served.headers["content-type"] == mime
    assert served.headers["x-content-type-options"] == "nosniff"
    assert served.headers["cache-control"].startswith("private")


async def test_fr025_new_note_with_first_image(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    data = _image("PNG", (20, 20))
    response = await api_client.post(
        "/api/notes", files={"file": ("a.png", data, "image/png")}, headers=_headers(access)
    )
    assert response.status_code == 201, response.text
    assert response.headers["etag"] == '"1"'
    note = response.json()
    # An image-only note is valid and TEXT (FR-025, BR-011).
    assert (note["note_type"], note["title"], note["content_html"]) == ("TEXT", "", None)
    assert len(note["images"]) == 1
    assert len(_stored_files(storage_root)) == 1
    board = (await api_client.get("/api/notes", headers=_headers(access))).json()
    assert board["others"][0]["images"][0]["id"] == note["images"][0]["id"]


async def test_fr025_new_note_with_image_and_text(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    response = await api_client.post(
        "/api/notes",
        files={"file": ("a.jpg", _image("JPEG", (20, 20)), "image/jpeg")},
        data={"title": " عکس ", "content_html": "<p>توضیح</p>"},
        headers=_headers(access),
    )
    assert response.status_code == 201, response.text
    assert (response.json()["title"], response.json()["content_html"]) == ("عکس", "<p>توضیح</p>")


async def test_fr025_new_note_bad_file_stores_nothing(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    response = await api_client.post(
        "/api/notes",
        files={"file": ("a.gif", _image("GIF"), "image/gif")},
        headers=_headers(access),
    )
    assert response.status_code == 422
    assert response.json()["code"] == "UNSUPPORTED_IMAGE_TYPE"
    count = await db_session.execute(text("SELECT count(*) FROM notes"))
    assert count.scalar_one() == 0
    assert _stored_files(storage_root) == []


async def test_fr025_new_note_failed_transaction_removes_file(api_client, db_session, storage_root):
    # The file is written first; when the transaction fails (here: a title
    # over 200 characters) it is deleted again (design document 4.7).
    access = await _signed_in(api_client, db_session)
    response = await api_client.post(
        "/api/notes",
        files={"file": ("a.jpg", _image("JPEG", (20, 20)), "image/jpeg")},
        data={"title": "ع" * 201},
        headers=_headers(access),
    )
    assert response.status_code == 422
    assert _stored_files(storage_root) == []


async def test_fr025_remove_image(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="سفر")
    added = await _upload(api_client, access, note_id, '"1"', _image("JPEG", (20, 20)))
    image_id = added.json()["images"][0]["id"]
    response = await _delete(api_client, access, note_id, image_id, '"2"')
    assert response.status_code == 200, response.text
    assert response.headers["etag"] == '"3"'
    assert response.json()["images"] == []
    assert await _image_rows(db_session, note_id) == []
    # The file is gone too (row first, then file: design document 5.1).
    assert _stored_files(storage_root) == []
    again = await _delete(api_client, access, note_id, image_id, '"3"')
    assert again.status_code == 404
    assert again.json()["code"] == "IMAGE_NOT_FOUND"


async def test_fr025_removing_last_image_keeps_note(api_client, db_session, storage_root):
    # Design document 4.5: the image-only note is not trashed at once; leaving
    # the editor does that.
    access = await _signed_in(api_client, db_session)
    created = await api_client.post(
        "/api/notes",
        files={"file": ("a.png", _image("PNG", (8, 8)), "image/png")},
        headers=_headers(access),
    )
    note = created.json()
    response = await _delete(api_client, access, note["id"], note["images"][0]["id"], '"1"')
    assert response.status_code == 200
    assert (await _row(db_session, note["id"]))["status"] == "ACTIVE"
    trashed = await _patch(api_client, access, note["id"], '"2"', finalize_empty_to_trash=True)
    assert trashed.status_code == 200


async def test_fr025_images_in_upload_order(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="ترتیب")
    first = await _upload(api_client, access, note_id, '"1"', _image("JPEG", (10, 10)))
    # Inside one test transaction now() does not move; date the first one back.
    await db_session.execute(
        text("UPDATE note_images SET created_at = now() - interval '1 minute'")
    )
    second = await _upload(api_client, access, note_id, '"2"', _image("PNG", (10, 10)))
    ids = [i["id"] for i in second.json()["images"]]
    assert ids[0] == first.json()["images"][0]["id"]
    assert [i["mime_type"] for i in second.json()["images"]] == ["image/jpeg", "image/png"]


async def test_fr025_image_keeps_note_valid(api_client, db_session, storage_root):
    # BR-011: with an image, the note may lose its title and body.
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="عنوان")
    await _upload(api_client, access, note_id, '"1"', _image("JPEG", (10, 10)))
    response = await _patch(api_client, access, note_id, '"2"', title="")
    assert response.status_code == 200


# --- NFR-005 and BR-018: what is refused -----------------------------------------------


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (_image("GIF"), "UNSUPPORTED_IMAGE_TYPE"),
        (b"<svg xmlns='http://www.w3.org/2000/svg'/>", "UNSUPPORTED_IMAGE_TYPE"),
        (b"\xff\xd8\xff" + os.urandom(200), "INVALID_IMAGE"),  # JPEG signature, not a JPEG
        (b"", "INVALID_IMAGE"),
    ],
)
async def test_br018_fake_or_unsupported_file(api_client, db_session, storage_root, data, code):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    response = await _upload(api_client, access, note_id, '"1"', data, "a.jpg", "image/jpeg")
    assert response.status_code == 422
    assert response.json()["code"] == code
    assert (await _row(db_session, note_id))["version"] == 1
    assert _stored_files(storage_root) == []


async def test_br018_file_over_5_mb(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    response = await _upload(api_client, access, note_id, '"1"', _padded_jpeg(FILE_LIMIT_BYTES + 1))
    assert response.status_code == 413
    assert response.json()["code"] == "FILE_TOO_LARGE"
    exactly = await _upload(api_client, access, note_id, '"1"', _padded_jpeg(FILE_LIMIT_BYTES))
    assert exactly.status_code == 200, exactly.text


async def test_br018_at_most_5_images(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    for n in range(5):
        ok = await _upload(api_client, access, note_id, f'"{n + 1}"', _image("JPEG", (10, 10)))
        assert ok.status_code == 200
    sixth = await _upload(api_client, access, note_id, '"6"', _image("JPEG", (10, 10)))
    assert sixth.status_code == 422
    assert sixth.json()["code"] == "TOO_MANY_IMAGES"
    assert len(await _image_rows(db_session, note_id)) == 5
    # The refused file does not stay in storage.
    assert len(_stored_files(storage_root)) == 5


async def test_br018_total_20_mb(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    four_mb = 4 * 1024 * 1024
    for n in range(4):
        await _upload(api_client, access, note_id, f'"{n + 1}"', _padded_jpeg(four_mb + 1024))
    # 4 x (4 MB + 1 KB) + 4 MB is over 20 MB.
    over = await _upload(api_client, access, note_id, '"5"', _padded_jpeg(four_mb))
    assert over.status_code == 422
    assert over.json()["code"] == "IMAGES_TOTAL_TOO_LARGE"
    assert len(_stored_files(storage_root)) == 4
    fits = await _upload(api_client, access, note_id, '"5"', _padded_jpeg(four_mb - 4096))
    assert fits.status_code == 200


# --- SRS 4.6, BR-013, FR-031 ------------------------------------------------------------


async def test_matrix_46_image(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    await _age(db_session, note_id)
    added = await _upload(api_client, access, note_id, '"1"', _image("JPEG", (10, 10)))
    assert added.headers["etag"] == '"2"'
    row = await _row(db_session, note_id)
    assert row["version"] == 2 and str(row["updated_at"]) != OLD_AS_READ
    await _age(db_session, note_id)
    removed = await _delete(api_client, access, note_id, added.json()["images"][0]["id"], '"2"')
    assert removed.headers["etag"] == '"3"'
    row = await _row(db_session, note_id)
    assert row["version"] == 3 and str(row["updated_at"]) != OLD_AS_READ
    # No snapshot for images (FR-025, SRS 4.6).
    assert await _versions(db_session, note_id) == []


async def test_br013_image_needs_current_version(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    missing = await _upload(api_client, access, note_id, None, _image("JPEG", (10, 10)))
    assert missing.status_code == 428
    added = await _upload(api_client, access, note_id, '"1"', _image("JPEG", (10, 10)))
    stale = await _upload(api_client, access, note_id, '"1"', _image("JPEG", (10, 10)))
    assert stale.status_code == 409
    assert stale.json() == {"code": "VERSION_CONFLICT", "detail": {"current_version": 2}}
    stale_delete = await _delete(
        api_client, access, note_id, added.json()["images"][0]["id"], '"1"'
    )
    assert stale_delete.status_code == 409
    assert len(_stored_files(storage_root)) == 1


async def test_fr031_trashed_note_images(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    added = await _upload(api_client, access, note_id, '"1"', _image("JPEG", (10, 10)))
    image_id = added.json()["images"][0]["id"]
    await _patch(api_client, access, note_id, '"2"', finalize_empty_to_trash=True)
    upload = await _upload(api_client, access, note_id, '"3"', _image("JPEG", (10, 10)))
    assert upload.json()["code"] == "NOTE_IS_TRASHED"
    removal = await _delete(api_client, access, note_id, image_id, '"3"')
    assert removal.json()["code"] == "NOTE_IS_TRASHED"
    # Viewing a trashed note's image is still allowed.
    assert (await _get(api_client, access, note_id, image_id)).status_code == 200


# --- NFR-010 and ADR-003 ----------------------------------------------------------------


async def test_nfr010_image_idor(api_client, db_session, storage_root):
    owner = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, owner, title="خصوصی")
    added = await _upload(api_client, owner, note_id, '"1"', _image("JPEG", (10, 10)))
    image_id = added.json()["images"][0]["id"]
    other = await _signed_in(api_client, db_session, "+989120000002")
    other_note = await _new(api_client, other, title="مال من")
    attempts = [
        await _get(api_client, other, note_id, image_id),
        # Own note id with someone else's image id.
        await _get(api_client, other, other_note, image_id),
        await _delete(api_client, other, note_id, image_id, '"2"'),
        await _upload(api_client, other, note_id, '"2"', _image("JPEG", (10, 10))),
    ]
    assert [r.status_code for r in attempts] == [404, 404, 404, 404]
    assert len(await _image_rows(db_session, note_id)) == 1
    # Without a session there is nothing at all.
    anonymous = await api_client.get(f"/api/notes/{note_id}/images/{image_id}")
    assert anonymous.status_code == 401
