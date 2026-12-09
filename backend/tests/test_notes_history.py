"""Version history: flush, list and .txt download (P5-T04).

FR-022, BR-016, UC-006 step 4; design document 2.7 and 4.4.
"""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tests.test_notes import _headers, _row, _signed_in
from tests.test_notes_edit import _new, _patch, _versions

pytestmark = pytest.mark.anyio


async def _flush(client: httpx.AsyncClient, access: str, note_id: str) -> httpx.Response:
    return await client.post(f"/api/notes/{note_id}/versions/flush", headers=_headers(access))


async def _list(client: httpx.AsyncClient, access: str, note_id: str) -> list[dict[str, Any]]:
    response = await client.get(f"/api/notes/{note_id}/versions", headers=_headers(access))
    assert response.status_code == 200, response.text
    data: list[dict[str, Any]] = response.json()
    return data


async def _snapshot(
    db_session: AsyncSession, note_id: str, title: str, content: str, hours_ago: int
) -> str:
    result = await db_session.execute(
        text(
            "INSERT INTO note_versions (note_id, note_type_snapshot, title_snapshot, "
            "content_plain_snapshot, created_at) "
            "VALUES (:id, :type, :title, CAST(:content AS jsonb), "
            "now() - :h * interval '1 hour') RETURNING id"
        ),
        {
            "id": uuid.UUID(note_id),
            "type": "CHECKLIST" if '"items"' in content else "TEXT",
            "title": title,
            "content": content,
            "h": hours_ago,
        },
    )
    return str(result.scalar_one())


# --- Rule 3: flush on leaving the editor -----------------------------------------


async def test_br016_flush_snapshots_current_state(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="یک")
    await _patch(api_client, access, note_id, '"1"', title="دو", first_save_in_session=True)
    before = await _row(db_session, note_id)
    response = await _flush(api_client, access, note_id)
    assert response.status_code == 200
    assert response.json() == {"created": True}
    titles = {v["title_snapshot"] for v in await _versions(db_session, note_id)}
    assert titles == {"یک", "دو"}
    # No If-Match, and neither version nor updated_at moves (SRS 4.6).
    after = await _row(db_session, note_id)
    assert (after["version"], after["updated_at"]) == (before["version"], before["updated_at"])


async def test_br016_flush_without_change_adds_nothing(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="یک")
    assert (await _flush(api_client, access, note_id)).json() == {"created": True}
    assert (await _flush(api_client, access, note_id)).json() == {"created": False}
    assert len(await _versions(db_session, note_id)) == 1


async def test_br016_flush_trashed_note(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    await _patch(api_client, access, note_id, '"1"', finalize_empty_to_trash=True)
    response = await _flush(api_client, access, note_id)
    assert response.status_code == 409
    assert response.json()["code"] == "NOTE_IS_TRASHED"


async def test_br016_thirty_first_drops_oldest(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="جاری")
    for n in range(1, 31):
        await _snapshot(db_session, note_id, f"قدیمی {n}", '{"text": ""}', n)
    assert (await _flush(api_client, access, note_id)).json() == {"created": True}
    entries = await _list(api_client, access, note_id)
    assert len(entries) == 30
    assert entries[0]["title"] == "جاری"
    assert entries[-1]["title"] == "قدیمی 29"


# --- FR-022: list ---------------------------------------------------------------------


async def test_fr022_list_newest_first(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    old = await _snapshot(db_session, note_id, "قدیم", '{"text": "a"}', 5)
    new = await _snapshot(db_session, note_id, "جدید", '{"items": []}', 1)
    entries = await _list(api_client, access, note_id)
    assert [(e["id"], e["title"], e["note_type"]) for e in entries] == [
        (new, "جدید", "CHECKLIST"),
        (old, "قدیم", "TEXT"),
    ]
    assert entries[0]["created_at"] > entries[1]["created_at"]


async def test_fr022_list_of_trashed_note_allowed(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    await _snapshot(db_session, note_id, "قدیم", '{"text": "a"}', 1)
    await _patch(api_client, access, note_id, '"1"', finalize_empty_to_trash=True)
    assert len(await _list(api_client, access, note_id)) == 1


async def test_fr022_history_of_other_users_note(api_client, db_session):
    owner = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, owner, title="x")
    version_id = await _snapshot(db_session, note_id, "راز", '{"text": "راز"}', 1)
    other = await _signed_in(api_client, db_session, "+989120000002")
    for response in (
        await api_client.get(f"/api/notes/{note_id}/versions", headers=_headers(other)),
        await api_client.get(
            f"/api/notes/{note_id}/versions/{version_id}", headers=_headers(other)
        ),
        await _flush(api_client, other, note_id),
    ):
        assert response.status_code == 404
        assert response.json()["code"] == "NOTE_NOT_FOUND"


async def test_fr022_version_of_another_note(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    first = await _new(api_client, access, title="یک")
    second = await _new(api_client, access, title="دو")
    version_id = await _snapshot(db_session, first, "یک", '{"text": ""}', 1)
    response = await api_client.get(
        f"/api/notes/{second}/versions/{version_id}", headers=_headers(access)
    )
    assert response.status_code == 404
    assert response.json()["code"] == "VERSION_NOT_FOUND"


# --- UC-006 step 4: .txt download ------------------------------------------------------


async def test_uc006_download_txt(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="جاری", content_html="<p>امروز</p>")
    version_id = await _snapshot(db_session, note_id, "خرید", '{"text": "نان\\nشیر"}', 2)
    before = await _row(db_session, note_id)
    response = await api_client.get(
        f"/api/notes/{note_id}/versions/{version_id}", headers=_headers(access)
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/plain; charset=utf-8"
    disposition = response.headers["content-disposition"]
    assert disposition.startswith('attachment; filename="note-version-')
    assert disposition.endswith('.txt"')
    assert response.content == "﻿خرید\r\n\r\nنان\r\nشیر".encode()
    # Downloading changes nothing in the current note (FR-022 postcondition).
    after = await _row(db_session, note_id)
    assert after == before


async def test_fr022_checklist_txt_format(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="x")
    version_id = await _snapshot(
        db_session,
        note_id,
        "",
        '{"items": [{"text": "نان", "is_checked": false}, {"text": "شیر", "is_checked": true}]}',
        1,
    )
    response = await api_client.get(
        f"/api/notes/{note_id}/versions/{version_id}", headers=_headers(access)
    )
    # No title: no title line and no blank line.
    assert response.content == "﻿[ ] نان\r\n[x] شیر".encode()


async def test_fr022_snapshot_keeps_checklist_display_order(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(
        api_client,
        access,
        note_type="CHECKLIST",
        items=[{"text": "تیک‌خورده", "is_checked": True}, {"text": "باز"}],
    )
    await _flush(api_client, access, note_id)
    [snapshot] = await _versions(db_session, note_id)
    assert snapshot["content_plain_snapshot"] == {
        "items": [
            {"text": "باز", "is_checked": False},
            {"text": "تیک‌خورده", "is_checked": True},
        ]
    }
