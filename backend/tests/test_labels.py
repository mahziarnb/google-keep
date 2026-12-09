"""Labels: list, create, rename and delete (P6-T05).

FR-027, BR-020, BR-021, NFR-010; design document 2.4, 4.1, 4.3 and 4.9.
"""

import asyncio
import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.domain.labels import normalize_label_name
from app.main import create_app
from tests.helpers import make_settings
from tests.test_auth_sessions import PASSWORD_HASH, _login
from tests.test_notes import _headers, _row, _signed_in
from tests.test_notes_edit import OLD_AS_READ, _age, _new, _versions

pytestmark = pytest.mark.anyio


async def _create(client: httpx.AsyncClient, access: str, name: Any) -> httpx.Response:
    return await client.post("/api/labels", json={"name": name}, headers=_headers(access))


async def _new_label(client: httpx.AsyncClient, access: str, name: str) -> str:
    response = await _create(client, access, name)
    assert response.status_code == 201, response.text
    label_id: str = response.json()["id"]
    return label_id


async def _rename(
    client: httpx.AsyncClient, access: str, label_id: str, name: Any
) -> httpx.Response:
    return await client.patch(
        f"/api/labels/{label_id}", json={"name": name}, headers=_headers(access)
    )


async def _list(client: httpx.AsyncClient, access: str) -> list[dict[str, Any]]:
    response = await client.get("/api/labels", headers=_headers(access))
    assert response.status_code == 200, response.text
    data: list[dict[str, Any]] = response.json()
    return data


async def _link(db_session: AsyncSession, note_id: str, label_id: str) -> None:
    # Assigning labels to notes is P6-T06; here the link is written directly.
    await db_session.execute(
        text("INSERT INTO note_labels (note_id, label_id) VALUES (:n, :l)"),
        {"n": uuid.UUID(note_id), "l": uuid.UUID(label_id)},
    )


async def _label_row(db_session: AsyncSession, label_id: str) -> dict[str, Any] | None:
    result = await db_session.execute(
        text("SELECT * FROM labels WHERE id = :id"), {"id": uuid.UUID(label_id)}
    )
    row = result.mappings().one_or_none()
    return dict(row) if row is not None else None


# --- FR-027: create, list, rename, delete -------------------------------------


async def test_fr027_create_and_list(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await _create(api_client, access, "  کار‌های خانه  ")
    assert response.status_code == 201, response.text
    label = response.json()
    # Trimmed; the ZWNJ inside the name is kept (BR-020).
    assert label["name"] == "کار‌های خانه"
    # now() is fixed inside a test transaction: date the first label back.
    await db_session.execute(
        text("UPDATE labels SET created_at = created_at - interval '1 minute' WHERE id = :id"),
        {"id": uuid.UUID(label["id"])},
    )
    second = await _new_label(api_client, access, "Work")
    assert [item["id"] for item in await _list(api_client, access)] == [label["id"], second]
    row = await _label_row(db_session, label["id"])
    assert row is not None
    assert row["normalized_name"] == "کار‌های خانه"


async def test_fr027_list_empty(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    assert await _list(api_client, access) == []


async def test_fr027_rename(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    label_id = await _new_label(api_client, access, "کار")
    response = await _rename(api_client, access, label_id, "  شخصی ")
    assert response.status_code == 200, response.text
    assert response.json()["name"] == "شخصی"
    row = await _label_row(db_session, label_id)
    assert row is not None
    assert row["normalized_name"] == "شخصی"
    # The old name is free again.
    assert (await _create(api_client, access, "کار")).status_code == 201


async def test_fr027_rename_case_only(api_client, db_session):
    # The same label may change case or ي/ك; it only clashes with other labels.
    access = await _signed_in(api_client, db_session)
    label_id = await _new_label(api_client, access, "work")
    response = await _rename(api_client, access, label_id, "Work")
    assert response.status_code == 200
    assert response.json()["name"] == "Work"


async def test_fr027_rename_to_existing_name(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    await _new_label(api_client, access, "کار")
    other = await _new_label(api_client, access, "شخصی")
    response = await _rename(api_client, access, other, "كار")
    assert response.status_code == 409
    assert response.json()["code"] == "LABEL_EXISTS"
    assert (await _label_row(db_session, other) or {})["name"] == "شخصی"


async def test_fr027_rename_changes_no_note(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    label_id = await _new_label(api_client, access, "کار")
    await _link(db_session, note_id, label_id)
    await _age(db_session, note_id)
    await _rename(api_client, access, label_id, "کارها")
    row = await _row(db_session, note_id)
    assert (row["version"], str(row["updated_at"])) == (1, OLD_AS_READ)


async def test_fr027_delete_keeps_notes(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="خرید", content_html="<p>#کار نان</p>")
    label_id = await _new_label(api_client, access, "کار")
    await _link(db_session, note_id, label_id)
    await _age(db_session, note_id)
    response = await api_client.delete(f"/api/labels/{label_id}", headers=_headers(access))
    assert response.status_code == 204
    assert await _label_row(db_session, label_id) is None
    links = await db_session.execute(
        text("SELECT count(*) FROM note_labels WHERE note_id = :n"), {"n": uuid.UUID(note_id)}
    )
    assert links.scalar_one() == 0
    # Design document 4.3: linked notes get a new updated_at, the same version
    # and no snapshot; the note and its text stay (FR-027).
    row = await _row(db_session, note_id)
    assert row["version"] == 1
    assert str(row["updated_at"]) != OLD_AS_READ
    assert row["status"] == "ACTIVE"
    assert row["content_plain_text"] == "#کار نان"
    assert await _versions(db_session, note_id) == []


async def test_fr027_delete_leaves_unlinked_notes(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    note_id = await _new(api_client, access, title="a")
    label_id = await _new_label(api_client, access, "کار")
    await _age(db_session, note_id)
    await api_client.delete(f"/api/labels/{label_id}", headers=_headers(access))
    assert str((await _row(db_session, note_id))["updated_at"]) == OLD_AS_READ


async def test_fr027_missing_label(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    missing = str(uuid.uuid4())
    assert (await _rename(api_client, access, missing, "x")).json()["code"] == "LABEL_NOT_FOUND"
    response = await api_client.delete(f"/api/labels/{missing}", headers=_headers(access))
    assert response.status_code == 404
    assert response.json()["code"] == "LABEL_NOT_FOUND"


async def test_fr027_needs_session(api_client):
    response = await api_client.get("/api/labels")
    assert response.status_code == 401


# --- BR-020: limit and length ---------------------------------------------------


async def test_br020_name_length(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    for bad in ["", "   ", "\t\n", "ب" * 51]:
        response = await _create(api_client, access, bad)
        assert response.status_code == 422, bad
        assert response.json()["code"] == "INVALID_LABEL_NAME"
    assert (await _create(api_client, access, "ب" * 50)).status_code == 201
    assert (await _create(api_client, access, "a")).status_code == 201
    label_id = (await _list(api_client, access))[0]["id"]
    response = await _rename(api_client, access, label_id, " ")
    assert response.json()["code"] == "INVALID_LABEL_NAME"


async def test_br020_name_must_be_text(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    for bad in [None, 5, ["a"]]:
        assert (await _create(api_client, access, bad)).status_code == 422
    response = await api_client.post(
        "/api/labels", json={"name": "a", "color": "x"}, headers=_headers(access)
    )
    assert response.status_code == 422


async def test_br020_limit_50(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    for n in range(50):
        await _new_label(api_client, access, f"l{n}")
    response = await _create(api_client, access, "l50")
    assert response.status_code == 422
    assert response.json()["code"] == "LABEL_LIMIT_REACHED"
    assert len(await _list(api_client, access)) == 50
    # Deleting one makes room again.
    first = (await _list(api_client, access))[0]["id"]
    await api_client.delete(f"/api/labels/{first}", headers=_headers(access))
    assert (await _create(api_client, access, "l50")).status_code == 201


async def test_br020_limit_is_per_user(api_client, db_session):
    first = await _signed_in(api_client, db_session)
    for n in range(50):
        await _new_label(api_client, first, f"l{n}")
    second = await _signed_in(api_client, db_session, phone="+989121111111")
    assert (await _create(api_client, second, "l0")).status_code == 201


async def test_br020_concurrent_creates_at_49(
    client_for, migrated_engine: AsyncEngine, test_database_url
):
    # Design document 4.9 and test 7: with 49 labels only one of two
    # simultaneous creates may succeed.
    phone = "+989177770051"
    async with migrated_engine.begin() as conn:
        user_id = (
            await conn.execute(
                text(
                    "INSERT INTO users (name, phone_e164, password_hash) "
                    "VALUES ('برچسب', :p, :h) RETURNING id"
                ),
                {"p": phone, "h": PASSWORD_HASH},
            )
        ).scalar_one()
        for n in range(49):
            await conn.execute(
                text("INSERT INTO labels (user_id, name, normalized_name) VALUES (:u, :n, :n)"),
                {"u": user_id, "n": f"l{n}"},
            )
    client = client_for(create_app(make_settings(database_url=test_database_url)))
    try:
        access, _ = await _login(client, "0" + phone[3:])
        responses = await asyncio.gather(_create(client, access, "x"), _create(client, access, "y"))
        assert sorted(r.status_code for r in responses) == [201, 422]
        async with migrated_engine.connect() as conn:
            count = await conn.execute(
                text("SELECT count(*) FROM labels WHERE user_id = :u"), {"u": user_id}
            )
            assert count.scalar_one() == 50
    finally:
        async with migrated_engine.begin() as conn:
            await conn.execute(text("DELETE FROM users WHERE phone_e164 = :p"), {"p": phone})


# --- BR-021: uniqueness after normalization -------------------------------------


def test_br021_normalization():
    assert normalize_label_name("  كتاب‌ها  ") == "کتاب‌ها"
    assert normalize_label_name("علي") == "علی"
    assert normalize_label_name("WoRK") == "work"
    # Only ي/ك and English case change: no merging of spaces, no other folding.
    assert normalize_label_name("a  b") == "a  b"
    assert normalize_label_name("Ä") == "Ä"
    # NFC: a decomposed character equals its composed form.
    assert normalize_label_name("آ") == normalize_label_name("آ")


async def test_br021_duplicate_with_arabic_letters(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    await _new_label(api_client, access, "کتابخانه ی من")
    for clash in ["كتابخانه ي من", "  کتابخانه ی من ", "كتابخانه ی من"]:
        response = await _create(api_client, access, clash)
        assert response.status_code == 409, clash
        assert response.json()["code"] == "LABEL_EXISTS"
    assert len(await _list(api_client, access)) == 1


async def test_br021_duplicate_ignores_english_case(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    await _new_label(api_client, access, "Work")
    assert (await _create(api_client, access, "WORK")).json()["code"] == "LABEL_EXISTS"


async def test_br021_same_name_other_user(api_client, db_session):
    first = await _signed_in(api_client, db_session)
    await _new_label(api_client, first, "کار")
    second = await _signed_in(api_client, db_session, phone="+989121111111")
    assert (await _create(api_client, second, "کار")).status_code == 201


# --- NFR-010: another user's label ------------------------------------------------


async def test_nfr010_label_idor(api_client, db_session):
    owner = await _signed_in(api_client, db_session)
    label_id = await _new_label(api_client, owner, "کار")
    other = await _signed_in(api_client, db_session, phone="+989121111111")
    assert await _list(api_client, other) == []
    renamed = await _rename(api_client, other, label_id, "دزدی")
    assert renamed.status_code == 404
    assert renamed.json()["code"] == "LABEL_NOT_FOUND"
    deleted = await api_client.delete(f"/api/labels/{label_id}", headers=_headers(other))
    assert deleted.status_code == 404
    assert (await _label_row(db_session, label_id) or {})["name"] == "کار"
