"""Name, password, email and mobile rules (P3-T01: BR-001 to BR-004)."""

from collections.abc import Callable

import pytest

from app.core.errors import AppError
from app.domain.validation import (
    normalize_contact,
    normalize_email,
    normalize_mobile,
    validate_name,
    validate_password,
)


def _code(func: Callable[[str], object], value: str) -> str:
    with pytest.raises(AppError) as excinfo:
        func(value)
    assert excinfo.value.status_code == 422
    return excinfo.value.code


# --- BR-001 -------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "stored"),
    [
        ("علی", "علی"),
        ("  علی رضایی  ", "علی رضایی"),
        ("Ali", "Ali"),
        ("علی‌اکبر", "علی‌اکبر"),  # ZWNJ
        ("ژاله-آرین", "ژاله-آرین"),
        ("O'Brien", "O'Brien"),
        ("آیدا ئیلا مؤمن ء ۀ", "آیدا ئیلا مؤمن ء ۀ"),
        ("علي كريمي", "علي كريمي"),  # Arabic ي/ك kept as typed
        ("آب", "آب"),  # NFC composes alef + madda into one letter
        ("اب", "اب"),  # 2 characters
        ("a" * 50, "a" * 50),
    ],
)
def test_br001_name_rules(raw, stored):
    assert validate_name(raw) == stored


@pytest.mark.parametrize(
    "raw",
    [
        "ع",  # too short
        "   ع   ",  # too short after trim
        "a" * 51,  # too long
        "علی۲",  # Persian digit
        "Ali2",  # Latin digit
        "علی_رضا",
        "علی.رضا",
        "Ali@home",
        "Émile",  # Latin letter outside A-Z
        "ریحانه😀",
        "",
    ],
)
def test_br001_name_rules_reject(raw):
    assert _code(validate_name, raw) == "INVALID_NAME"


# --- BR-002 -------------------------------------------------------------


@pytest.mark.parametrize(
    "password",
    [
        "abcdefgh",
        "Password1",
        "12345678a",
        "رمزعبور۱۲a",  # Persian is allowed as long as one A-Z/a-z is present
        "a" + "!" * 63,  # 64
        " spaced pass ",  # spaces are part of the password
    ],
)
def test_br002_password_policy(password):
    assert validate_password(password) == password


@pytest.mark.parametrize(
    "password",
    ["abc1234", "12345678", "!@#$%^&*", "رمزعبور۱۲۳۴", "a" * 65, ""],
)
def test_br002_password_policy_reject(password):
    assert _code(validate_password, password) == "INVALID_PASSWORD"


def test_br002_password_is_case_sensitive():
    assert validate_password("Abcdefgh") != validate_password("abcdefgh")


# --- BR-003 -------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "stored"),
    [
        ("  Ali.Rezaei+Notes@Example.COM ", "ali.rezaei+notes@example.com"),
        ("a@b.co", "a@b.co"),
    ],
)
def test_br003_email_normalization(raw, stored):
    assert normalize_email(raw) == stored


@pytest.mark.parametrize(
    "raw",
    ["ali", "ali@", "@example.com", "ali@example", "ali @example.com", "a@@b.com", ""],
)
def test_br003_email_rejects_invalid(raw):
    assert _code(normalize_email, raw) == "INVALID_EMAIL"


def test_br003_email_max_length():
    local = "a" * 64
    domain = ("b" * 63 + ".") * 3 + "com"
    email = f"{local}@{domain}"[:254]
    assert len(normalize_email(email)) <= 254
    assert _code(normalize_email, "a" * 250 + "@b.com") == "INVALID_EMAIL"


# --- BR-004 -------------------------------------------------------------


@pytest.mark.parametrize(
    "raw",
    ["09123456789", "+989123456789", " 09123456789 ", "۰۹۱۲۳۴۵۶۷۸۹", "+٩٨٩١٢٣٤٥٦٧٨٩"],
)
def test_br004_mobile_e164(raw):
    # UC-001 step 1: stored as +989123456789.
    assert normalize_mobile(raw) == "+989123456789"


@pytest.mark.parametrize(
    "raw",
    [
        "9123456789",
        "989123456789",
        "00989123456789",
        "+98912345678",
        "0912345678",
        "091234567890",
        "02112345678",  # landline
        "+12025550123",  # not Iranian
        "0912 345 6789",
        "0912-345-6789",
        "",
    ],
)
def test_br004_mobile_rejects_invalid(raw):
    assert _code(normalize_mobile, raw) == "INVALID_PHONE"


def test_contact_field_detects_email_or_mobile():
    assert normalize_contact(" Ali@Example.com") == ("EMAIL", "ali@example.com")
    assert normalize_contact("09123456789") == ("PHONE", "+989123456789")
    assert _code(normalize_contact, "ali") == "INVALID_PHONE"
