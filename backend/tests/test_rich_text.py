"""Rich text cleaning (P5-T03): FR-018, BR-014, NFR-006, BR-012; A-31, ADR-011."""

import pytest

from app.domain.rich_text import clean_body, plain_text, sanitize_html
from tests.test_notes import _create, _row, _signed_in

pytestmark = pytest.mark.anyio


def test_fr018_allowed_formatting_is_kept():
    html = "<h1>عنوان</h1><h2>زیر</h2><p><b>پر</b> <i>کج</i> <u>زیرخط</u> عادی</p>"
    assert sanitize_html(html) == html


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        ("<p>a<script>alert(1)</script>b</p>", "<p>ab</p>"),
        ("<p>a<style>p{}</style>b</p>", "<p>ab</p>"),
        ('<p><img src="x" onerror="alert(1)">a</p>', "<p>a</p>"),
        ('<p onclick="x()" style="color:red" class="c">a</p>', "<p>a</p>"),
        ('<b onmouseover="x()">a</b>', "<b>a</b>"),
        ('<p><iframe src="javascript:alert(1)"></iframe>a</p>', "<p>a</p>"),
        ("<p>a<!-- comment -->b</p>", "<p>ab</p>"),
        ("<svg><script>alert(1)</script></svg>", ""),
    ],
)
def test_nfr006_xss_removed(raw, clean):
    assert sanitize_html(raw) == clean


def test_br014_links_become_plain_text():
    raw = '<p><a href="https://example.com" target="_blank">https://example.com</a></p>'
    assert sanitize_html(raw) == "<p>https://example.com</p>"


def test_br014_other_tags_keep_text_only():
    # TipTap's defaults (A-31 turns them off) and anything else outside the list.
    raw = "<p><strong>a</strong><em>b</em>c<br>d</p><ul><li>e</li></ul><h3>f</h3>"
    assert sanitize_html(raw) == "<p>abcd</p>ef"


def test_br014_typed_html_stays_text():
    # A user who types "<b>" sees it as text; it is stored escaped.
    raw = "<p>&lt;b&gt;bold&lt;/b&gt;</p>"
    assert sanitize_html(raw) == raw
    assert plain_text(raw) == "<b>bold</b>"


def test_br012_plain_text_one_line_per_block():
    html = "<h1>عنوان</h1><p>خط <b>اول</b></p><p></p><p>خط&nbsp;دوم &amp; سوم</p>"
    assert plain_text(html) == "عنوان\nخط اول\n\nخط دوم & سوم"


def test_br011_whitespace_only_body_is_no_body():
    assert clean_body("<p>  </p><h2>\t</h2>") is None
    assert clean_body(None) is None
    assert clean_body("<p>x</p>") == ("<p>x</p>", "x")


async def test_nfr006_stored_html_is_sanitized(api_client, db_session):
    access = await _signed_in(api_client, db_session)
    response = await _create(
        api_client,
        access,
        content_html='<p onclick="x()">سلام<script>alert(1)</script> <a href="u">لینک</a></p>',
    )
    assert response.status_code == 201
    assert response.json()["content_html"] == "<p>سلام لینک</p>"
    row = await _row(db_session, response.json()["id"])
    assert row["content_html"] == "<p>سلام لینک</p>"
    assert row["content_plain_text"] == "سلام لینک"
