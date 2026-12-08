"""Name, password, email and mobile rules (P3-T01: BR-001 to BR-004).

Each function returns the value to store, or raises AppError(422) with a
fixed code (ADR-013). frontend/src/lib/validation.ts repeats the same rules
for early messages; the backend never relies on it.
"""

import re
import unicodedata
from typing import Literal

from app.core.digits import normalize_digits
from app.core.errors import AppError

NAME_MIN, NAME_MAX = 2, 50
PASSWORD_MIN, PASSWORD_MAX = 8, 64
EMAIL_MAX = 254

# BR-001, design document 2.3: the Persian alphabet (with آ ئ ؤ ء ۀ and the
# Arabic forms ي ك), A-Z, a-z, space, ZWNJ, hyphen and apostrophe.
PERSIAN_LETTERS = "ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی" + "آئؤءۀ" + "يك"
ZWNJ = "‌"
_NAME_CHARS = frozenset(PERSIAN_LETTERS + "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
_NAME_CHARS |= frozenset(" " + ZWNJ + "-'")

_PASSWORD_LETTER = re.compile(r"[A-Za-z]")
# Design document 2.6.
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
# BR-004: Iranian mobiles only, written 09... or +989...
_MOBILE_LOCAL = re.compile(r"^09[0-9]{9}$")
_MOBILE_E164 = re.compile(r"^\+989[0-9]{9}$")

ContactType = Literal["EMAIL", "PHONE"]


def validate_name(value: str) -> str:
    """BR-001: NFC, strip, 2 to 50 allowed characters. Stored as typed."""
    name = unicodedata.normalize("NFC", value).strip()
    if not NAME_MIN <= len(name) <= NAME_MAX:
        raise AppError(422, "INVALID_NAME", {"field": "name", "reason": "length"})
    if any(ch not in _NAME_CHARS for ch in name):
        raise AppError(422, "INVALID_NAME", {"field": "name", "reason": "characters"})
    return name


def validate_password(value: str) -> str:
    """BR-002: 8 to 64 characters with at least one English letter.

    Case-sensitive and never trimmed or changed; the plain text is only
    passed on to the hash and never stored or logged (NFR-001).
    """
    if not PASSWORD_MIN <= len(value) <= PASSWORD_MAX:
        raise AppError(422, "INVALID_PASSWORD", {"field": "password", "reason": "length"})
    if not _PASSWORD_LETTER.search(value):
        raise AppError(422, "INVALID_PASSWORD", {"field": "password", "reason": "letter"})
    return value


def normalize_email(value: str) -> str:
    """BR-003: strip and lower-case; dots and '+' are kept as they are."""
    email = value.strip().lower()
    if len(email) > EMAIL_MAX or not _EMAIL.match(email):
        raise AppError(422, "INVALID_EMAIL", {"field": "email"})
    return email


def normalize_mobile(value: str) -> str:
    """BR-004: 09xxxxxxxxx or +989xxxxxxxxx (any digit script) to +989xxxxxxxxx."""
    mobile = normalize_digits(value.strip())
    if _MOBILE_E164.match(mobile):
        return mobile
    if _MOBILE_LOCAL.match(mobile):
        return "+98" + mobile[1:]
    raise AppError(422, "INVALID_PHONE", {"field": "phone"})


def normalize_contact(value: str) -> tuple[ContactType, str]:
    """One "email or mobile" field: '@' means email, anything else a mobile."""
    if "@" in value:
        return "EMAIL", normalize_email(value)
    return "PHONE", normalize_mobile(value)
