"""Split a PostgreSQL script into single statements (P2-T01).

The first migration runs the reference DDL file unchanged (ADR-004). asyncpg
sends each statement as a prepared statement, which takes only one command at
a time, so the script is cut at the semicolons that end a statement. A
semicolon inside a string ('...'), a quoted name ("..."), a dollar-quoted body
($$...$$ or $tag$...$tag$) or a comment does not end a statement.
"""

import re

_DOLLAR_TAG = re.compile(r"\$[A-Za-z_]*\$")


def split_statements(script: str) -> list[str]:
    statements: list[str] = []
    current: list[str] = []
    i = 0
    n = len(script)
    while i < n:
        ch = script[i]
        if script.startswith("--", i):
            # Line comment: dropped up to the end of the line.
            end = script.find("\n", i)
            i = n if end == -1 else end
            continue
        if script.startswith("/*", i):
            end = script.find("*/", i + 2)
            if end == -1:
                raise ValueError("unterminated block comment")
            i = end + 2
            continue
        if ch in ("'", '"'):
            end = _quoted_end(script, i, ch)
            current.append(script[i:end])
            i = end
            continue
        if ch == "$":
            tag = _DOLLAR_TAG.match(script, i)
            if tag:
                close = script.find(tag.group(), tag.end())
                if close == -1:
                    raise ValueError(f"unterminated dollar quote {tag.group()}")
                end = close + len(tag.group())
                current.append(script[i:end])
                i = end
                continue
        if ch == ";":
            _flush(current, statements)
            i += 1
            continue
        current.append(ch)
        i += 1
    _flush(current, statements)
    return statements


def _quoted_end(script: str, start: int, quote: str) -> int:
    """Index just past the closing quote; a doubled quote is an escaped one."""
    i = start + 1
    while True:
        close = script.find(quote, i)
        if close == -1:
            raise ValueError(f"unterminated {quote} quote")
        if script.startswith(quote * 2, close):
            i = close + 2
            continue
        return close + 1


def _flush(current: list[str], statements: list[str]) -> None:
    statement = "".join(current).strip()
    current.clear()
    if statement:
        statements.append(statement)
