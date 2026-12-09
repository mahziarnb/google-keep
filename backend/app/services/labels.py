"""Labels: list, create, rename and delete (P6-T05: FR-027, BR-020, BR-021).

* Names are trimmed and 1 to 50 characters (BR-020). Uniqueness is per
  user on normalize_label_name(): ي/ك count as ی/ک and English letters
  ignore case (BR-021, design document 2.4). A clash is 409 LABEL_EXISTS.
* Creating takes the user's board mutex (design document 4.1, item 9), so
  two creates at 49 labels cannot both pass the 50-label check (4.9).
* Renaming changes only labels.updated_at; no note changes (4.3).
* Deleting first locks the linked notes (ORDER BY id) and moves their
  updated_at, without touching version (4.3, SRS 4.6); the cascade then
  removes the links. Notes and their text stay as they were (FR-027).
* Another user's label is 404, like a missing one (NFR-010).
"""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db import transaction
from app.domain.labels import LABELS_MAX, normalize_label_name, validate_label_name
from app.models.labels import Label, NoteLabel
from app.models.notes import Note
from app.services.board import lock_board


@dataclass(frozen=True)
class LabelView:
    id: uuid.UUID
    name: str
    created_at: datetime
    updated_at: datetime


def _view(label: Label) -> LabelView:
    return LabelView(
        id=label.id, name=label.name, created_at=label.created_at, updated_at=label.updated_at
    )


def label_not_found() -> AppError:
    return AppError(404, "LABEL_NOT_FOUND")


def label_exists() -> AppError:
    return AppError(409, "LABEL_EXISTS", {"field": "name"})


def _is_unique_violation(exc: IntegrityError) -> bool:
    return "uq_labels_user_normalized" in str(exc.orig)


async def list_labels(session: AsyncSession, user_id: uuid.UUID) -> list[LabelView]:
    """The user's labels, oldest first."""
    rows = await session.scalars(
        select(Label).where(Label.user_id == user_id).order_by(Label.created_at, Label.id)
    )
    return [_view(label) for label in rows]


async def _taken(
    session: AsyncSession, user_id: uuid.UUID, normalized: str, other_than: uuid.UUID | None
) -> bool:
    query = select(Label.id).where(Label.user_id == user_id, Label.normalized_name == normalized)
    if other_than is not None:
        query = query.where(Label.id != other_than)
    return (await session.execute(query.limit(1))).first() is not None


async def create_label(session: AsyncSession, user_id: uuid.UUID, raw_name: str) -> LabelView:
    name = validate_label_name(raw_name)
    normalized = normalize_label_name(name)
    async with transaction(session):
        await lock_board(session, user_id)
        if await _taken(session, user_id, normalized, None):
            raise label_exists()
        count = (
            await session.execute(
                select(func.count()).select_from(Label).where(Label.user_id == user_id)
            )
        ).scalar_one()
        if count >= LABELS_MAX:
            raise AppError(422, "LABEL_LIMIT_REACHED", {"max": LABELS_MAX})
        label = Label(user_id=user_id, name=name, normalized_name=normalized)
        session.add(label)
        await session.flush()
        await session.refresh(label)
        return _view(label)


async def rename_label(
    session: AsyncSession, user_id: uuid.UUID, label_id: uuid.UUID, raw_name: str
) -> LabelView:
    name = validate_label_name(raw_name)
    normalized = normalize_label_name(name)
    async with transaction(session):
        label = (
            await session.execute(
                select(Label)
                .where(Label.id == label_id, Label.user_id == user_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        ).scalar_one_or_none()
        if label is None:
            raise label_not_found()
        if label.name == name:
            return _view(label)
        if await _taken(session, user_id, normalized, label.id):
            raise label_exists()
        try:
            # A savepoint: a rename racing a create of the same name ends in
            # 409, not in a broken transaction.
            async with session.begin_nested():
                renamed = (
                    await session.execute(
                        update(Label)
                        .where(Label.id == label.id)
                        .values(name=name, normalized_name=normalized, updated_at=func.now())
                        .returning(Label)
                        .execution_options(populate_existing=True, synchronize_session=False)
                    )
                ).scalar_one()
        except IntegrityError as exc:
            if not _is_unique_violation(exc):
                raise
            raise label_exists() from exc
        return _view(renamed)


async def delete_label(session: AsyncSession, user_id: uuid.UUID, label_id: uuid.UUID) -> None:
    async with transaction(session):
        exists = (
            await session.execute(
                select(Label.id).where(Label.id == label_id, Label.user_id == user_id)
            )
        ).first()
        if exists is None:
            raise label_not_found()
        linked = select(NoteLabel.note_id).where(NoteLabel.label_id == label_id)
        note_ids = list(
            await session.scalars(
                select(Note.id)
                .where(Note.user_id == user_id, Note.id.in_(linked))
                .order_by(Note.id)
                .with_for_update()
            )
        )
        if note_ids:
            await session.execute(
                update(Note)
                .where(Note.id.in_(note_ids))
                .values(updated_at=func.now())
                .execution_options(synchronize_session=False)
            )
        await session.execute(delete(Label).where(Label.id == label_id, Label.user_id == user_id))
