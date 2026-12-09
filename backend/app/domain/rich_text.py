"""Rich text cleaning and plain text extraction (P5-T03: FR-018, BR-014, NFR-006, BR-012).

The editor (TipTap, A-31) produces only <p>, <h1>, <h2>, <b>, <i> and <u>.
Whatever the client sends is still treated as untrusted: nh3 keeps exactly
those tags with no attributes at all (ADR-011). Any other tag is removed but
its text is kept, so a pasted link becomes plain text (BR-014); <script> and
<style> are removed together with their content; comments are dropped.

The plain text is what the user sees: one line per block (p, h1, h2), with
character references decoded. It is stored in notes.content_plain_text for
search (FR-026), version snapshots (FR-022) and the 20,000-character limit
(BR-012), which therefore never counts formatting.
"""

from html.parser import HTMLParser

import nh3

ALLOWED_TAGS = frozenset({"b", "i", "u", "h1", "h2", "p"})
BLOCK_TAGS = frozenset({"p", "h1", "h2"})


def sanitize_html(raw: str) -> str:
    """The allowlist of ADR-011: six tags, no attributes, no comments."""
    return nh3.clean(
        raw,
        tags=set(ALLOWED_TAGS),
        attributes={},
        link_rel=None,
        strip_comments=True,
    )


class _TextCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self._current: list[str] = []

    def _end_line(self) -> None:
        self.lines.append("".join(self._current))
        self._current = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # Text before a block (outside any block) is a line of its own.
        if tag in BLOCK_TAGS and self._current:
            self._end_line()

    def handle_endtag(self, tag: str) -> None:
        if tag in BLOCK_TAGS:
            self._end_line()

    def handle_data(self, data: str) -> None:
        self._current.append(data)

    def text(self) -> str:
        self.close()
        if self._current:
            self._end_line()
        return "\n".join(self.lines)


def plain_text(clean_html: str) -> str:
    """Visible text of sanitized HTML: blocks joined by newlines."""
    collector = _TextCollector()
    collector.feed(clean_html)
    return collector.text()


def clean_body(raw: str | None) -> tuple[str, str] | None:
    """(content_html, content_plain_text), or None when nothing visible is left.

    A body of whitespace only is no body (BR-011): both columns stay NULL.
    """
    if raw is None:
        return None
    html = sanitize_html(raw)
    text = plain_text(html)
    if not text.strip():
        return None
    return html, text
