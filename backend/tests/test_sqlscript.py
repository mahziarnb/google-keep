"""Splitting the DDL script into statements (P2-T01)."""

import pytest

from app.sqlscript import split_statements


def test_split_simple_statements():
    assert split_statements("SELECT 1; SELECT 2;\n") == ["SELECT 1", "SELECT 2"]


def test_split_keeps_last_statement_without_semicolon():
    assert split_statements("SELECT 1;\nSELECT 2") == ["SELECT 1", "SELECT 2"]


def test_split_ignores_semicolons_in_strings_and_names():
    script = "SELECT 'a;b', 'it''s;'; SELECT \"odd;name\" FROM t;"
    assert split_statements(script) == ["SELECT 'a;b', 'it''s;'", 'SELECT "odd;name" FROM t']


def test_split_keeps_dollar_quoted_bodies_whole():
    script = (
        "CREATE FUNCTION f() RETURNS int LANGUAGE SQL AS $$ SELECT 1; $$;\n"
        "CREATE FUNCTION g() RETURNS int LANGUAGE SQL AS $body$ SELECT 2; $body$;"
    )
    assert split_statements(script) == [
        "CREATE FUNCTION f() RETURNS int LANGUAGE SQL AS $$ SELECT 1; $$",
        "CREATE FUNCTION g() RETURNS int LANGUAGE SQL AS $body$ SELECT 2; $body$",
    ]


def test_split_dollar_inside_string_is_not_a_quote():
    # The DDL's phone regex ends in '$' inside a string literal.
    script = r"SELECT 'x' ~ '^\+989[0-9]{9}$'; SELECT 2;"
    assert split_statements(script) == [r"SELECT 'x' ~ '^\+989[0-9]{9}$'", "SELECT 2"]


def test_split_drops_comments():
    script = "-- a; comment\nSELECT 1; /* block; */ SELECT 2; -- end"
    assert split_statements(script) == ["SELECT 1", "SELECT 2"]


@pytest.mark.parametrize("script", ["SELECT 'open", 'SELECT "open', "SELECT $$ open", "/* open"])
def test_split_rejects_unterminated(script):
    with pytest.raises(ValueError):
        split_statements(script)
