"""Persian and Arabic-Indic digits to Latin digits (ADR-013).

The frontend converts digits before sending, but the backend repeats it and
never relies on the client: "۰۹۱۲" and "٠٩١٢" both become "0912".
"""

_PERSIAN = "۰۱۲۳۴۵۶۷۸۹"  # U+06F0 .. U+06F9
_ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"  # U+0660 .. U+0669
_LATIN = "0123456789"

_TABLE = str.maketrans(_PERSIAN + _ARABIC_INDIC, _LATIN * 2)


def normalize_digits(text: str) -> str:
    """Return `text` with every Persian or Arabic-Indic digit replaced by 0-9."""
    return text.translate(_TABLE)
