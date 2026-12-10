"""IDOR matrix: every endpoint that takes a record id, called by another user (P8-T02).

NFR-010: a user reaches only records whose user_id is their own: notes,
checklist items, images, labels and version history. Each request below is
sent by user A with ids that belong to user B (or a mix of A's and B's ids).
Every one must answer 404 with a *_NOT_FOUND code, the same answer as for an
id that does not exist, so ids of other users cannot even be confirmed; and
B's records must be exactly as before.

`test_nfr010_idor_matrix_covers_every_id_route` keeps the matrix complete: a
new route with an id in its path fails it until it is added here.
"""

import uuid
from dataclasses import dataclass, field
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tests.test_labels import _new_label
from tests.test_note_images import _upload, storage_root  # noqa: F401 (fixture: files go to a temp dir)
from tests.test_notes import _headers, _signed_in
from tests.test_notes_edit import _new
from tests.test_notes_history import _snapshot
from tests.test_profile_avatar import _image

# Uploaded files go to a temporary folder (storage_root), never /app/storage.
pytestmark = [pytest.mark.anyio, pytest.mark.usefixtures("storage_root")]

# Path templates with an id that are not per-user records, and why.
NOT_USER_RECORDS = {
    # Guest registration: the id is only usable together with the contact's
    # OTP step and the continuation cookie (FR-001 to FR-003, P3-T03/T04).
    "/api/auth/register/{registration_id}",
    "/api/auth/register/{registration_id}/otp",
    # {kind} is "email" or "phone" of the signed-in user, not a record id.
    "/api/profile/contacts/{kind}",
    "/api/profile/contacts/{kind}/verify",
    "/api/profile/contacts/{kind}/request",
    "/api/profile/contacts/{kind}/remove",
}


@dataclass
class Ids:
    note: str  # B's note with an image, a label and a version
    trashed: str  # B's note in the trash
    image: str
    version: str
    label: str
    own_note: str  # A's
    own_label: str  # A's


@dataclass
class Attempt:
    method: str
    template: str
    params: dict[str, str]
    if_match: bool = False
    json: dict[str, Any] | None = None
    files: dict[str, Any] | None = field(default=None)

    @property
    def path(self) -> str:
        return self.template.format(**self.params)


def _attempts(ids: Ids) -> list[Attempt]:
    n, t, img, v, lb = ids.note, ids.trashed, ids.image, ids.version, ids.label
    mine, my_label = ids.own_note, ids.own_label
    note = "/api/notes/{note_id}"
    jpeg = {"file": ("x.jpg", _image("JPEG", (10, 10)), "image/jpeg")}
    return [
        # Notes and checklist items (items travel inside the note, FR-023).
        Attempt("GET", note, {"note_id": n}),
        Attempt("PATCH", note, {"note_id": n}, True, {"title": "x"}),
        Attempt("PATCH", note, {"note_id": n}, True, {"items": [{"text": "x"}]}),
        Attempt("DELETE", note, {"note_id": t}),
        Attempt("POST", note + "/pin", {"note_id": n}, True),
        Attempt("POST", note + "/unpin", {"note_id": n}, True),
        Attempt("POST", note + "/archive", {"note_id": n}, True),
        Attempt("POST", note + "/unarchive", {"note_id": n}, True),
        Attempt("POST", note + "/color", {"note_id": n}, True, {"color_code": "STORM"}),
        Attempt("POST", note + "/copy", {"note_id": n}),
        Attempt("POST", note + "/convert", {"note_id": n}, True, {"to_type": "CHECKLIST"}),
        Attempt("POST", note + "/move", {"note_id": n}, json={"previous_id": None}),
        Attempt("POST", note + "/trash", {"note_id": n}, True),
        Attempt("POST", note + "/restore", {"note_id": t}, True),
        # Images.
        Attempt("POST", note + "/images", {"note_id": n}, True, files=jpeg),
        Attempt("GET", note + "/images/{image_id}", {"note_id": n, "image_id": img}),
        Attempt("GET", note + "/images/{image_id}", {"note_id": mine, "image_id": img}),
        Attempt("DELETE", note + "/images/{image_id}", {"note_id": n, "image_id": img}, True),
        Attempt("DELETE", note + "/images/{image_id}", {"note_id": mine, "image_id": img}, True),
        # Version history.
        Attempt("POST", note + "/versions/flush", {"note_id": n}),
        Attempt("GET", note + "/versions", {"note_id": n}),
        Attempt("GET", note + "/versions/{version_id}", {"note_id": n, "version_id": v}),
        Attempt("GET", note + "/versions/{version_id}", {"note_id": mine, "version_id": v}),
        # Labels and note-label links, in every mix of owners.
        Attempt("PATCH", "/api/labels/{label_id}", {"label_id": lb}, json={"name": "x"}),
        Attempt("DELETE", "/api/labels/{label_id}", {"label_id": lb}),
        Attempt("GET", "/api/labels/{label_id}/notes", {"label_id": lb}),
        Attempt("PUT", note + "/labels/{label_id}", {"note_id": n, "label_id": my_label}),
        Attempt("PUT", note + "/labels/{label_id}", {"note_id": mine, "label_id": lb}),
        Attempt("DELETE", note + "/labels/{label_id}", {"note_id": n, "label_id": lb}),
        Attempt("DELETE", note + "/labels/{label_id}", {"note_id": mine, "label_id": lb}),
    ]


async def _setup(api_client: httpx.AsyncClient, db_session: AsyncSession) -> tuple[str, Ids, str]:
    owner = await _signed_in(api_client, db_session, "+989120000001")
    note = await _new(api_client, owner, title="خصوصی", content_html="<p>راز</p>")
    added = await _upload(api_client, owner, note, '"1"', _image("JPEG", (10, 10)))
    assert added.status_code == 200, added.text
    image = added.json()["images"][0]["id"]
    label = await _new_label(api_client, owner, "شخصی")
    linked = await api_client.put(f"/api/notes/{note}/labels/{label}", headers=_headers(owner))
    assert linked.status_code == 200, linked.text
    version = await _snapshot(db_session, note, "خصوصی", '{"text": "قدیمی"}', 2)
    trashed = await _new(api_client, owner, title="دورریختنی")
    gone = await api_client.post(
        f"/api/notes/{trashed}/trash", headers={**_headers(owner), "If-Match": '"1"'}
    )
    assert gone.status_code == 200, gone.text

    intruder = await _signed_in(api_client, db_session, "+989120000002")
    own_note = await _new(api_client, intruder, title="مال من")
    own_label = await _new_label(api_client, intruder, "کار")
    return intruder, Ids(note, trashed, image, version, label, own_note, own_label), owner


async def _state(db_session: AsyncSession, ids: Ids) -> dict[str, Any]:
    """Everything of B's that a successful attack would change."""

    async def rows(sql: str, **params: Any) -> list[tuple[Any, ...]]:
        result = await db_session.execute(text(sql), params)
        return [tuple(r) for r in result.all()]

    note_ids = [uuid.UUID(ids.note), uuid.UUID(ids.trashed)]
    return {
        "notes": await rows(
            "SELECT id, version, status, is_pinned, color_code, title, note_type, sort_order "
            "FROM notes WHERE id = ANY(:ids) ORDER BY id",
            ids=note_ids,
        ),
        "images": await rows(
            "SELECT id, file_url FROM note_images WHERE note_id = :n", n=uuid.UUID(ids.note)
        ),
        "versions": await rows(
            "SELECT id FROM note_versions WHERE note_id = :n ORDER BY id", n=uuid.UUID(ids.note)
        ),
        "label": await rows("SELECT name FROM labels WHERE id = :l", l=uuid.UUID(ids.label)),
        "links": await rows(
            "SELECT note_id, label_id FROM note_labels WHERE note_id = ANY(:ids) ORDER BY 1, 2",
            ids=note_ids,
        ),
        "b_notes": await rows(
            "SELECT count(*) FROM notes n JOIN users u ON u.id = n.user_id "
            "WHERE u.phone_e164 = '+989120000001'"
        ),
    }


async def _send(client: httpx.AsyncClient, access: str, attempt: Attempt) -> httpx.Response:
    headers = _headers(access)
    if attempt.if_match:
        headers["If-Match"] = '"1"'
    return await client.request(
        attempt.method, attempt.path, headers=headers, json=attempt.json, files=attempt.files
    )


async def test_nfr010_idor_matrix(api_client, db_session):
    intruder, ids, owner = await _setup(api_client, db_session)
    # Control: the ids are real; their owner can read every one of them.
    for attempt in _attempts(ids):
        if attempt.method == "GET" and ids.own_note not in attempt.params.values():
            response = await _send(api_client, owner, attempt)
            assert response.status_code == 200, (attempt.path, response.text)
    before = await _state(db_session, ids)

    failures = []
    for attempt in _attempts(ids):
        response = await _send(api_client, intruder, attempt)
        code = response.json().get("code", "") if response.content else ""
        if response.status_code != 404 or not code.endswith("_NOT_FOUND"):
            failures.append(f"{attempt.method} {attempt.path}: {response.status_code} {code}")
    assert failures == []
    assert await _state(db_session, ids) == before


async def test_nfr010_idor_answer_equals_unknown_id(api_client, db_session):
    # Another user's id gets exactly the answer of an id that does not exist.
    intruder, ids, _ = await _setup(api_client, db_session)
    unknown = str(uuid.uuid4())
    fake = Ids(unknown, unknown, unknown, unknown, unknown, ids.own_note, ids.own_label)
    for real, missing in zip(_attempts(ids), _attempts(fake), strict=True):
        a = await _send(api_client, intruder, real)
        b = await _send(api_client, intruder, missing)
        assert (a.status_code, a.json()) == (b.status_code, b.json()), real.path


async def test_nfr010_idor_ids_in_bodies_and_queries(api_client, db_session):
    intruder, ids, _ = await _setup(api_client, db_session)
    before = await _state(db_session, ids)
    # Moving one's own note next to another user's note.
    move = await api_client.post(
        f"/api/notes/{ids.own_note}/move",
        json={"previous_id": ids.note},
        headers=_headers(intruder),
    )
    assert move.status_code == 404, move.text
    # Searching with another user's label finds nothing of theirs.
    search = await api_client.get(
        "/api/search", params={"label_id": ids.label}, headers=_headers(intruder)
    )
    unknown = await api_client.get(
        "/api/search", params={"label_id": str(uuid.uuid4())}, headers=_headers(intruder)
    )
    assert (search.status_code, search.json()) == (200, {"notes": []})
    assert (unknown.status_code, unknown.json()) == (200, {"notes": []})
    assert await _state(db_session, ids) == before


async def test_nfr010_idor_matrix_covers_every_id_route(api_app: FastAPI):
    ids = Ids(*(str(uuid.uuid4()) for _ in range(7)))
    covered = {a.template for a in _attempts(ids)} | NOT_USER_RECORDS
    with_ids = {p for p in api_app.openapi()["paths"] if "{" in p}
    assert with_ids - covered == set()
