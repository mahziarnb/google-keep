"""Note content rules shared by the note services (FR-015, BR-011, BR-012, BR-017).

These checks run in the service before anything is written; the DDL CHECK
constraints (title trimmed, item text 1 to 500, plain text <= 20,000) are the
last line of defence behind them.
"""

from dataclasses import dataclass
from typing import Literal

from app.core.errors import AppError

NoteType = Literal["TEXT", "CHECKLIST"]

TITLE_MAX = 200  # BR-012, after trimming
BODY_MAX = 20_000  # BR-012 visible characters; BR-017 checklist total
ITEMS_MAX = 200  # BR-017 valid (non-empty) items
ITEM_MAX = 500  # BR-017 characters per item, after trimming


@dataclass(frozen=True)
class ItemIn:
    text: str
    is_checked: bool = False


def validate_title(raw: str) -> str:
    """BR-012: trimmed; no title is the empty string, never NULL (design document 2.2)."""
    title = raw.strip()
    if len(title) > TITLE_MAX:
        raise AppError(422, "TITLE_TOO_LONG", {"field": "title", "max": TITLE_MAX})
    return title


def validate_items(raw: list[ItemIn]) -> list[ItemIn]:
    """BR-017: drop empty items (BR-011: they are not content), then check the limits.

    The order of the list is the display order.
    """
    items = [ItemIn(i.text.strip(), i.is_checked) for i in raw if i.text.strip()]
    if len(items) > ITEMS_MAX:
        raise AppError(422, "CHECKLIST_TOO_MANY_ITEMS", {"max": ITEMS_MAX})
    if any(len(i.text) > ITEM_MAX for i in items):
        raise AppError(422, "CHECKLIST_ITEM_TOO_LONG", {"max": ITEM_MAX})
    if sum(len(i.text) for i in items) > BODY_MAX:
        raise AppError(422, "CONTENT_TOO_LONG", {"max": BODY_MAX})
    return items


def check_body_length(plain_text: str) -> None:
    """BR-012: visible characters only, so formatting is not counted."""
    if len(plain_text) > BODY_MAX:
        raise AppError(422, "CONTENT_TOO_LONG", {"max": BODY_MAX})


def has_valid_content(
    title: str, plain_text: str | None, items: list[ItemIn], image_count: int = 0
) -> bool:
    """BR-011: a non-empty title, body text, checklist item or at least one image.

    Whitespace alone, colour, labels, pin and empty items do not count. The
    arguments are already trimmed and filtered by the functions above.
    """
    return bool(title) or bool(plain_text and plain_text.strip()) or bool(items) or image_count > 0


def note_empty() -> AppError:
    return AppError(422, "NOTE_EMPTY")
