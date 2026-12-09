"""Profile picture (P4-T04: FR-014, BR-010, NFR-005, NFR-010)."""

from io import BytesIO
from pathlib import Path

import httpx
import pytest
from PIL import Image
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.body_limit import FILE_LIMIT_BYTES
from app.images.validation import sniff
from app.security.cookies import ACCESS_COOKIE
from app.storage import LocalDiskStorage
from tests.test_auth_sessions import ORIGIN, _insert_user, _login

pytestmark = pytest.mark.anyio


@pytest.fixture
def storage_root(api_app, tmp_path: Path) -> Path:
    api_app.state.storage = LocalDiskStorage(tmp_path)
    return tmp_path


def _image(fmt: str, size: tuple[int, int] = (800, 800), **save: object) -> bytes:
    out = BytesIO()
    mode = "RGBA" if fmt in ("PNG", "WEBP", "GIF") else "RGB"
    Image.new(mode, size, (200, 30, 30)).save(out, format=fmt, **save)
    return out.getvalue()


def _jpeg_with_exif() -> bytes:
    exif = Image.Exif()
    exif[0x010F] = "SecretCamera"  # Make
    exif[0x0112] = 1  # Orientation
    exif[0x8825] = {2: (35.0, 41.0, 0.0)}  # GPSInfo, GPSLatitude
    return _image("JPEG", exif=exif.tobytes())


async def _signed_in(api_client: httpx.AsyncClient, db_session: AsyncSession, phone: str) -> str:
    await _insert_user(db_session, phone)
    access, _ = await _login(api_client, "0" + phone[3:])
    return access


async def _upload(
    client: httpx.AsyncClient,
    access: str,
    data: bytes,
    name: str = "a.jpg",
    ctype: str = "image/jpeg",
) -> httpx.Response:
    return await client.post(
        "/api/profile/avatar",
        files={"file": (name, data, ctype)},
        headers={"Origin": ORIGIN, "Cookie": f"{ACCESS_COOKIE.name}={access}"},
    )


async def _get(client: httpx.AsyncClient, access: str) -> httpx.Response:
    return await client.get(
        "/api/profile/avatar", headers={"Cookie": f"{ACCESS_COOKIE.name}={access}"}
    )


async def _key(db_session: AsyncSession, phone: str) -> str | None:
    row = await db_session.execute(
        text("SELECT avatar_url FROM users WHERE phone_e164 = :p"), {"p": phone}
    )
    key: str | None = row.scalar_one()
    return key


PHONE_A = "+989123456789"
PHONE_B = "+989123450000"


async def test_fr014_upload_square_jpeg_resized_and_served(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session, PHONE_A)
    response = await _upload(api_client, access, _image("JPEG", (1200, 1200)))
    assert response.status_code == 200, response.text
    assert response.json()["avatar_url"].startswith("/api/profile/avatar?v=")

    key = await _key(db_session, PHONE_A)
    # ADR-005: a relative key only, never a path or URL.
    assert key is not None and key.startswith("avatars/") and key.endswith(".jpg")
    assert (storage_root / key).is_file()

    served = await _get(api_client, access)
    assert served.status_code == 200
    assert served.headers["content-type"] == "image/jpeg"
    assert served.headers["cache-control"] == "private, no-cache"
    with Image.open(BytesIO(served.content)) as image:
        assert image.format == "JPEG"
        assert image.size == (512, 512)


async def test_fr014_small_png_kept_size_and_format(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session, PHONE_A)
    response = await _upload(api_client, access, _image("PNG", (300, 300)), "x.png", "image/png")
    assert response.status_code == 200
    with Image.open(BytesIO((await _get(api_client, access)).content)) as image:
        assert image.format == "PNG"
        assert image.size == (300, 300)


async def test_nfr005_exif_removed(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session, PHONE_A)
    original = _jpeg_with_exif()
    with Image.open(BytesIO(original)) as image:
        assert image.getexif()  # the test file really has EXIF
    assert (await _upload(api_client, access, original)).status_code == 200
    stored = (storage_root / str(await _key(db_session, PHONE_A))).read_bytes()
    with Image.open(BytesIO(stored)) as image:
        assert not image.getexif()
        assert "exif" not in image.info
    assert b"SecretCamera" not in stored


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (_image("WEBP"), "UNSUPPORTED_IMAGE_TYPE"),
        (_image("GIF"), "UNSUPPORTED_IMAGE_TYPE"),
        (
            b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>',
            "UNSUPPORTED_IMAGE_TYPE",
        ),
        (b"%PDF-1.7 not an image", "UNSUPPORTED_IMAGE_TYPE"),
        # A JPEG signature followed by garbage: the real structure is checked.
        (b"\xff\xd8\xff" + b"\x00" * 200, "INVALID_IMAGE"),
        (b"", "INVALID_IMAGE"),
    ],
    ids=["webp", "gif", "svg", "pdf", "fake-jpeg", "empty"],
)
async def test_nfr005_magic_bytes(api_client, db_session, storage_root, data, code):
    access = await _signed_in(api_client, db_session, PHONE_A)
    # The client's file name and Content-Type claim a JPEG every time.
    response = await _upload(api_client, access, data, "photo.jpg", "image/jpeg")
    assert response.status_code == 422
    assert response.json()["code"] == code
    assert await _key(db_session, PHONE_A) is None
    assert not any(storage_root.rglob("*.*"))


async def test_nfr005_type_from_content_not_name(api_client, db_session, storage_root):
    # A PNG sent as "photo.jpg" with image/jpeg is stored as the PNG it is.
    access = await _signed_in(api_client, db_session, PHONE_A)
    response = await _upload(
        api_client, access, _image("PNG", (100, 100)), "photo.jpg", "image/jpeg"
    )
    assert response.status_code == 200
    assert str(await _key(db_session, PHONE_A)).endswith(".png")
    assert (await _get(api_client, access)).headers["content-type"] == "image/png"


async def test_br010_not_square_rejected(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session, PHONE_A)
    response = await _upload(api_client, access, _image("JPEG", (800, 600)))
    assert response.status_code == 422
    assert response.json()["code"] == "IMAGE_NOT_SQUARE"


async def test_br010_dimensions_over_4096_rejected(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session, PHONE_A)
    data = _image("PNG", (4097, 4097))
    assert len(data) < FILE_LIMIT_BYTES
    response = await _upload(api_client, access, data, "big.png", "image/png")
    assert response.status_code == 422
    assert response.json()["code"] == "IMAGE_DIMENSIONS_TOO_LARGE"


async def test_br010_file_over_5mb_rejected(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session, PHONE_A)
    data = b"\xff\xd8\xff" + b"\x01" * FILE_LIMIT_BYTES
    response = await _upload(api_client, access, data)
    assert response.status_code == 413
    assert response.json()["code"] == "FILE_TOO_LARGE"
    assert await _key(db_session, PHONE_A) is None


async def test_br010_large_body_refused_before_parsing(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session, PHONE_A)
    response = await api_client.post(
        "/api/profile/avatar",
        content=b"x" * (FILE_LIMIT_BYTES + 128 * 1024),
        headers={
            "Origin": ORIGIN,
            "Cookie": f"{ACCESS_COOKIE.name}={access}",
            "Content-Type": "multipart/form-data; boundary=xyz",
        },
    )
    assert response.status_code == 413
    assert response.json()["code"] == "FILE_TOO_LARGE"


async def test_fr014_replace_deletes_old_file(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session, PHONE_A)
    first = await _upload(api_client, access, _image("JPEG", (200, 200)))
    old_key = await _key(db_session, PHONE_A)
    second = await _upload(api_client, access, _image("PNG", (200, 200)), "b.png", "image/png")
    new_key = await _key(db_session, PHONE_A)
    assert old_key != new_key
    assert first.json()["avatar_url"] != second.json()["avatar_url"]
    assert not (storage_root / str(old_key)).exists()
    assert (storage_root / str(new_key)).is_file()
    # BR-010: at most one picture.
    assert len([p for p in storage_root.rglob("*") if p.is_file()]) == 1


async def test_fr014_delete(api_client, db_session, storage_root):
    access = await _signed_in(api_client, db_session, PHONE_A)
    await _upload(api_client, access, _image("JPEG", (200, 200)))
    key = await _key(db_session, PHONE_A)
    headers = {"Origin": ORIGIN, "Cookie": f"{ACCESS_COOKIE.name}={access}"}
    assert (await api_client.delete("/api/profile/avatar", headers=headers)).status_code == 204
    assert await _key(db_session, PHONE_A) is None
    assert not (storage_root / str(key)).exists()
    missing = await _get(api_client, access)
    assert missing.status_code == 404
    assert missing.json()["code"] == "AVATAR_NOT_FOUND"
    # Deleting again is not an error.
    assert (await api_client.delete("/api/profile/avatar", headers=headers)).status_code == 204
    profile = await api_client.get("/api/profile", headers={"Cookie": headers["Cookie"]})
    assert profile.json()["avatar_url"] is None


async def test_nfr010_avatar_idor(api_client, db_session, storage_root):
    # User B can never get user A's picture: the endpoint has no id and
    # always serves the caller's own file.
    access_a = await _signed_in(api_client, db_session, PHONE_A)
    access_b = await _signed_in(api_client, db_session, PHONE_B)
    await _upload(api_client, access_a, _image("JPEG", (200, 200)))
    assert (await _get(api_client, access_b)).status_code == 404
    assert (await api_client.get("/api/profile/avatar")).status_code == 401
    # Caddy never serves the storage volume (ADR-003); no other route either.
    key = str(await _key(db_session, PHONE_A))
    assert (await api_client.get(f"/api/{key}")).status_code == 404


async def test_fr014_upload_needs_a_session(api_client, storage_root):
    response = await api_client.post(
        "/api/profile/avatar",
        files={"file": ("a.jpg", _image("JPEG", (100, 100)), "image/jpeg")},
        headers={"Origin": ORIGIN},
    )
    assert response.status_code == 401
    assert not any(storage_root.rglob("*.*"))


async def test_nfr005_sniff_signatures():
    assert sniff(b"\xff\xd8\xff\xe0rest") == "image/jpeg"
    assert sniff(b"\x89PNG\r\n\x1a\nrest") == "image/png"
    assert sniff(b"RIFF\x00\x00\x00\x00WEBPrest") == "image/webp"
    assert sniff(b"GIF89a") is None
    assert sniff(b"RIFF\x00\x00\x00\x00WAVE") is None
