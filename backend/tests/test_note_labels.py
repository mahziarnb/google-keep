"""Labels on notes and the label view (P6-T06).

FR-028, BR-013, BR-021, BR-023, UC-005, NFR-010; SRS 4.6; design document
4.2 and 4.3.
"""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tests.test_labels import _new_label
from tests.test_notes import _board, _headers, _row, _signed_in
from tests.test_notes_edit import OLD_AS_READ, _age, _new, _patch, _versions
from tests.test_notes_order import _pin, _set

pytestmark = pytest.mark.anyio


async def _link(
    client: httpx.AsyncClient, access: str, note_id: str, label_id: str, *, linked: bool = True
) -> httpx.Response:
    url = f"/api/notes/{note_id}/labels/{label_id}"
    if linked:
        return await client.put(url, headers=_headers(access))
    return await client.delete(url, headers=_headers(access))


async def _label_notes(
    client: httpx.AsyncClient, access: str, label_id: str
) -> dict[str, list[str]]:
    response = await client.get(f"/api/labels/{label_id}/notes", headers=_headers(access))
    assert response.status_code == 200, response.text
    data: dict[str, Any] = response.json()
    return {section: [n["id"] for n in notes] for section, notes in data.items()}


async def _links(db_session: AsyncSession, note_id: str) -> int:
    result = await db_session.execute(
        text("SELECT count(*) FROM note_labels WHERE note_id = :n"), {"n": uuid.UUID(note_id)}
    )
    count: int = result.scalar_one()
    return count


# --- FR-028: link and unlink --------------------------------------------------------


async def test_fr028_link_and_unlink(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="خرید")
    work = await _new_label(api_client, access, "کار")
    # now() is fixed inside a test transaction: date the first label back.
    await db_session.execute(
        text("UPDATE labels SET created_at = created_at - interval '1 minute' WHERE id = :id"),
        {"id": uuid.UUID(work)},
    )
    home = await _new_label(api_client, access, "خانه")
    response = await _link(api_client, access, note_id, work)
    assert response.status_code == 200, response.text
    assert response.json()["labels"] == [{"id": work, "name": "کار"}]
    await _link(api_client, access, note_id, home)
    note = (await api_client.get(f"/api/notes/{note_id}", headers=_headers(access))).json()
    assert [label["id"] for label in note["labels"]] == [work, home]
    assert (await _board(api_client, access))["others"][0]["labels"] == note["labels"]
    response = await _link(api_client, access, note_id, work, linked=False)
    assert response.status_code == 200
    assert response.json()["labels"] == [{"id": home, "name": "خانه"}]
    assert await _links(db_session, note_id) == 1


async def test_fr028_new_note_has_no_labels(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await api_client.post("/api/notes", json={"title": "a"}, headers=_headers(access))
    assert response.json()["labels"] == []


async def test_fr028_link_twice_changes_nothing(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    label_id = await _new_label(api_client, access, "کار")
    await _link(api_client, access, note_id, label_id)
    await _age(db_session, note_id)
    again = await _link(api_client, access, note_id, label_id)
    assert again.status_code == 200
    assert await _links(db_session, note_id) == 1
    assert str((await _row(db_session, note_id))["updated_at"]) == OLD_AS_READ
    other = await _new_label(api_client, access, "خانه")
    missing = await _link(api_client, access, note_id, other, linked=False)
    assert missing.status_code == 200
    assert str((await _row(db_session, note_id))["updated_at"]) == OLD_AS_READ


async def test_fr028_archived_note_can_be_labelled(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    label_id = await _new_label(api_client, access, "کار")
    await _set(db_session, note_id, status="ARCHIVED")
    response = await _link(api_client, access, note_id, label_id)
    assert response.status_code == 200
    assert response.json()["status"] == "ARCHIVED"


async def test_fr028_trashed_note_is_read_only(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    label_id = await _new_label(api_client, access, "کار")
    await _link(api_client, access, note_id, label_id)
    await _patch(api_client, access, note_id, '"1"', finalize_empty_to_trash=True)
    for linked in (True, False):
        response = await _link(api_client, access, note_id, label_id, linked=linked)
        assert response.status_code == 409
        assert response.json()["code"] == "NOTE_IS_TRASHED"
    assert await _links(db_session, note_id) == 1


async def test_fr028_missing_note_or_label(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    label_id = await _new_label(api_client, access, "کار")
    missing = str(uuid.uuid4())
    response = await _link(api_client, access, missing, label_id)
    assert (response.status_code, response.json()["code"]) == (404, "NOTE_NOT_FOUND")
    response = await _link(api_client, access, note_id, missing)
    assert (response.status_code, response.json()["code"]) == (404, "LABEL_NOT_FOUND")
    response = await api_client.get(f"/api/labels/{missing}/notes", headers=_headers(access))
    assert (response.status_code, response.json()["code"]) == (404, "LABEL_NOT_FOUND")


async def test_fr028_deleting_hashtag_text_keeps_link(api_client, db_session):
    # The link is independent of the text: removing "#کار" keeps it.
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a", content_html="<p>نان #کار</p>")
    label_id = await _new_label(api_client, access, "کار")
    await _link(api_client, access, note_id, label_id)
    edited = await _patch(api_client, access, note_id, '"1"', content_html="<p>نان</p>")
    assert edited.status_code == 200, edited.text
    assert edited.json()["labels"] == [{"id": label_id, "name": "کار"}]


async def test_fr028_renaming_label_keeps_note_text(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a", content_html="<p>#کار</p>")
    label_id = await _new_label(api_client, access, "کار")
    await _link(api_client, access, note_id, label_id)
    await api_client.patch(
        f"/api/labels/{label_id}", json={"name": "شغل"}, headers=_headers(access)
    )
    note = (await api_client.get(f"/api/notes/{note_id}", headers=_headers(access))).json()
    assert note["content_html"] == "<p>#کار</p>"
    assert note["labels"] == [{"id": label_id, "name": "شغل"}]


async def test_uc005_hashtag(api_client, db_session):
    # Typing "#name" without picking a suggestion is plain text (BR-021):
    # saving it creates no link, even when a label with that name exists.
    access = await _signed_in(api_client, db_session)
    await _new_label(api_client, access, "کار")
    created = await api_client.post(
        "/api/notes", json={"content_html": "<p>جلسه #کار</p>"}, headers=_headers(access)
    )
    note_id = created.json()["id"]
    assert created.json()["labels"] == []
    edited = await _patch(api_client, access, note_id, '"1"', content_html="<p>#کار #کار</p>")
    assert edited.json()["labels"] == []
    assert await _links(db_session, note_id) == 0
    checklist = await api_client.post(
        "/api/notes",
        json={"note_type": "CHECKLIST", "items": [{"text": "#کار"}]},
        headers=_headers(access),
    )
    assert checklist.json()["labels"] == []
    # Picking the suggestion links it; creating from the suggestion is
    # POST /api/labels followed by the link.
    new_label = await _new_label(api_client, access, "جلسه")
    linked = await _link(api_client, access, note_id, new_label)
    assert linked.json()["labels"] == [{"id": new_label, "name": "جلسه"}]


# --- SRS 4.6 and BR-013: independent of the version ---------------------------------


async def test_matrix_46_label(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    label_id = await _new_label(api_client, access, "کار")
    await _age(db_session, note_id)
    response = await _link(api_client, access, note_id, label_id)
    assert response.headers["etag"] == '"1"'
    row = await _row(db_session, note_id)
    assert row["version"] == 1
    assert str(row["updated_at"]) != OLD_AS_READ
    await _age(db_session, note_id)
    await _link(api_client, access, note_id, label_id, linked=False)
    row = await _row(db_session, note_id)
    assert row["version"] == 1
    assert str(row["updated_at"]) != OLD_AS_READ
    assert await _versions(db_session, note_id) == []


async def test_br013_label_no_version(api_client, db_session):
    # No If-Match is needed, and a stale one is ignored: no 409.
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    label_id = await _new_label(api_client, access, "کار")
    await _patch(api_client, access, note_id, '"1"', title="b")
    response = await api_client.put(
        f"/api/notes/{note_id}/labels/{label_id}",
        headers={**_headers(access), "If-Match": '"1"'},
    )
    assert response.status_code == 200
    assert response.headers["etag"] == '"2"'
    # The editor's version stays valid after a link change.
    assert (await _patch(api_client, access, note_id, '"2"', title="c")).status_code == 200


# --- FR-028 step 3: the label view ----------------------------------------------------


async def test_fr028_label_view(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    label_id = await _new_label(api_client, access, "کار")
    other_label = await _new_label(api_client, access, "خانه")
    pinned = await _new(api_client, access, title="pinned")
    older = await _new(api_client, access, title="older")
    newer = await _new(api_client, access, title="newer")
    archived = await _new(api_client, access, title="archived")
    trashed = await _new(api_client, access, title="trashed")
    unlinked = await _new(api_client, access, title="unlinked")
    for note_id in (pinned, older, newer, archived, trashed):
        await _link(api_client, access, note_id, label_id)
    await _link(api_client, access, unlinked, other_label)
    await _pin(api_client, access, pinned, 1)
    await _set(db_session, archived, status="ARCHIVED")
    await _patch(api_client, access, trashed, '"1"', finalize_empty_to_trash=True)
    assert await _label_notes(api_client, access, label_id) == {
        "pinned": [pinned],
        "others": [newer, older],
        "archived": [archived],
    }
    assert await _label_notes(api_client, access, other_label) == {
        "pinned": [],
        "others": [unlinked],
        "archived": [],
    }


async def test_fr028_label_view_empty(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    label_id = await _new_label(api_client, access, "کار")
    assert await _label_notes(api_client, access, label_id) == {
        "pinned": [],
        "others": [],
        "archived": [],
    }


# --- NFR-010 -----------------------------------------------------------------------


async def test_nfr010_note_label_idor(api_client, db_session):
    owner = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, owner, title="a")
    label_id = await _new_label(api_client, owner, "کار")
    other = await _signed_in(api_client, db_session, phone="+989121111111")
    other_note = await _new(api_client, other, title="b")
    other_label = await _new_label(api_client, other, "کار")
    # Someone else's note, someone else's label, or both: 404, nothing linked.
    response = await _link(api_client, other, note_id, other_label)
    assert (response.status_code, response.json()["code"]) == (404, "NOTE_NOT_FOUND")
    response = await _link(api_client, other, other_note, label_id)
    assert (response.status_code, response.json()["code"]) == (404, "LABEL_NOT_FOUND")
    response = await _link(api_client, other, note_id, label_id)
    assert response.status_code == 404
    response = await api_client.get(f"/api/labels/{label_id}/notes", headers=_headers(other))
    assert response.status_code == 404
    assert await _links(db_session, note_id) == 0
    assert await _links(db_session, other_note) == 0
