"""Label name rules (P6-T05: FR-027, BR-020, BR-021; design document 2.4)."""

import unicodedata

from app.core.errors import AppError

LABEL_NAME_MAX = 50  # BR-020, after trimming
LABELS_MAX = 50  # BR-020, per user

# BR-021: Arabic yeh and kaf count as their Persian forms; only English
# letters are lower-cased (str.lower() would also fold other scripts).
_FOLD = str.maketrans({"ي": "ی", "ك": "ک"} | {chr(c): chr(c + 32) for c in range(65, 91)})


def validate_label_name(value: str) -> str:
    """BR-020: NFC and trimmed, 1 to 50 characters; ZWNJ is allowed. Stored as typed."""
    name = unicodedata.normalize("NFC", value).strip()
    if not 1 <= len(name) <= LABEL_NAME_MAX:
        raise AppError(422, "INVALID_LABEL_NAME", {"field": "name", "max": LABEL_NAME_MAX})
    return name


def normalize_label_name(name: str) -> str:
    """Design document 2.4: the key for per-user uniqueness. Nothing else changes."""
    return unicodedata.normalize("NFC", name).strip().translate(_FOLD)
