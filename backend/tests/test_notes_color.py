"""Note colour (P6-T04).

FR-026, BR-019, BR-013, BR-023, NFR-010; SRS 4.6.
"""

import typing

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.notes import ColorCode
from tests.test_notes import _board, _headers, _row, _signed_in
from tests.test_notes_edit import OLD_AS_READ, _age, _new, _patch, _versions
from tests.test_notes_order import _set

pytestmark = pytest.mark.anyio

PALETTE = [
    "DEFAULT",
    "CORAL",
    "PEACH",
    "SAND",
    "MINT",
    "SAGE",
    "FOG",
    "STORM",
    "DUSK",
    "BLOSSOM",
    "CLAY",
    "CHALK",
]


async def _color(
    client: httpx.AsyncClient, access: str, note_id: str, version: int | None, color: object
) -> httpx.Response:
    headers = _headers(access)
    if version is not None:
        headers["If-Match"] = f'"{version}"'
    return await client.post(
        f"/api/notes/{note_id}/color", json={"color_code": color}, headers=headers
    )


async def test_fr026_change_color(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    response = await _color(api_client, access, note_id, 1, "STORM")
    assert response.status_code == 200, response.text
    assert response.headers["etag"] == '"2"'
    assert response.json()["color_code"] == "STORM"
    assert response.json()["version"] == 2
    assert (await _board(api_client, access))["others"][0]["color_code"] == "STORM"
    back = await _color(api_client, access, note_id, 2, "DEFAULT")
    assert back.json()["color_code"] == "DEFAULT"
    assert back.headers["etag"] == '"3"'


async def test_br019_palette(api_client, db_session):
    # The API accepts exactly the 12 SRS values, the same set as the DDL CHECK.
    assert list(typing.get_args(ColorCode)) == PALETTE
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    version = 1
    for color in PALETTE[1:] + ["DEFAULT"]:
        response = await _color(api_client, access, note_id, version, color)
        assert response.status_code == 200, (color, response.text)
        version += 1
        assert response.json()["color_code"] == color
    for bad in ["storm", "RED", "#FFFFFF", "", None, 3]:
        response = await _color(api_client, access, note_id, version, bad)
        assert response.status_code == 422, bad
        assert response.json()["code"] == "VALIDATION_ERROR"
    assert (await _row(db_session, note_id))["version"] == version


async def test_fr026_rejects_extra_fields(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    response = await api_client.post(
        f"/api/notes/{note_id}/color",
        json={"color_code": "MINT", "background": "x.png"},
        headers={**_headers(access), "If-Match": '"1"'},
    )
    assert response.status_code == 422


async def test_fr026_same_color_changes_nothing(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    await _age(db_session, note_id)
    response = await _color(api_client, access, note_id, 1, "DEFAULT")
    assert response.status_code == 200
    assert response.headers["etag"] == '"1"'
    row = await _row(db_session, note_id)
    assert row["version"] == 1
    assert str(row["updated_at"]) == OLD_AS_READ


async def test_br013_color_needs_current_version(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    missing = await _color(api_client, access, note_id, None, "MINT")
    assert missing.status_code == 428
    stale = await _color(api_client, access, note_id, 4, "MINT")
    assert stale.status_code == 409
    assert stale.json()["code"] == "VERSION_CONFLICT"
    assert stale.json()["detail"] == {"current_version": 1}
    assert (await _row(db_session, note_id))["color_code"] == "DEFAULT"


async def test_matrix_46_color(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    await _age(db_session, note_id)
    await _color(api_client, access, note_id, 1, "SAGE")
    row = await _row(db_session, note_id)
    assert row["color_code"] == "SAGE"
    assert row["version"] == 2
    assert str(row["updated_at"]) != OLD_AS_READ
    assert await _versions(db_session, note_id) == []


async def test_fr026_archived_note_keeps_status(api_client, db_session: AsyncSession):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    await _set(db_session, note_id, status="ARCHIVED")
    response = await _color(api_client, access, note_id, 1, "DUSK")
    assert response.status_code == 200
    assert response.json()["status"] == "ARCHIVED"


async def test_fr026_trashed_note_cannot_change_color(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    await _patch(api_client, access, note_id, '"1"', finalize_empty_to_trash=True)
    response = await _color(api_client, access, note_id, 2, "MINT")
    assert response.status_code == 409
    assert response.json()["code"] == "NOTE_IS_TRASHED"


async def test_nfr010_color_other_users_note(api_client, db_session):
    owner = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, owner, title="a")
    other = await _signed_in(api_client, db_session, phone="+989121111111")
    response = await _color(api_client, other, note_id, 1, "MINT")
    assert response.status_code == 404
    assert response.json()["code"] == "NOTE_NOT_FOUND"
    assert (await _row(db_session, note_id))["color_code"] == "DEFAULT"
