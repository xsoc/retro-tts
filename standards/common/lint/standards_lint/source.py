"""Splits source text into code and comment parts, line by line."""

from __future__ import annotations

from dataclasses import dataclass

ESCAPE = "\\"


@dataclass(frozen=True)
class Syntax:
    """How one language writes comments and strings."""

    line_comment: str
    block_comment: tuple[str, str] | None = None
    # Longest first, so a triple quote is never read as three single ones.
    quotes: tuple[str, ...] = ('"', "'")
    # Quotes whose strings may run past the end of a line.
    multiline_quotes: tuple[str, ...] = ()
    # Shell: "#" starts a comment only at the start of a word ("$#" is code).
    comment_needs_word_start: bool = False


@dataclass(frozen=True)
class SourceLine:
    """One line of a file, split into its parts.

    ``code`` has comments removed and every character inside a string replaced
    by a space, so it keeps the line's columns; ``text`` has comments removed
    and strings kept; ``comment`` is the comment's text without its marker.
    """

    number: int
    raw: str
    code: str
    text: str
    comment: str

    @property
    def has_code(self) -> bool:
        return bool(self.code.strip())


class _Scanner:
    """Walks a file once, carrying open strings and block comments across lines."""

    def __init__(self, syntax: Syntax) -> None:
        self.syntax = syntax
        self.open_quote: str | None = None
        self.in_block = False

    def split(self, number: int, raw: str) -> SourceLine:
        code: list[str] = []
        text: list[str] = []
        comment: list[str] = []
        i = 0
        while i < len(raw):
            if self.in_block:
                i = self._read_block_comment(raw, i, comment, code, text)
            elif self.open_quote:
                i = self._read_string(raw, i, code, text)
            else:
                start = self._comment_start(raw, i)
                if start == "line":
                    comment.append(raw[i + len(self.syntax.line_comment) :])
                    break
                if start == "block":
                    self.in_block = True
                    i += len(self.syntax.block_comment[0])
                    continue
                quote = next((q for q in self.syntax.quotes if raw.startswith(q, i)), None)
                if quote:
                    self.open_quote = quote
                    code.append(quote)
                    text.append(quote)
                    i += len(quote)
                    continue
                code.append(raw[i])
                text.append(raw[i])
                i += 1
        if self.open_quote and self.open_quote not in self.syntax.multiline_quotes:
            self.open_quote = None
        return SourceLine(number, raw, "".join(code), "".join(text), " ".join(comment))

    def _comment_start(self, raw: str, i: int) -> str | None:
        block = self.syntax.block_comment
        if block and raw.startswith(block[0], i):
            return "block"
        word_start = not self.syntax.comment_needs_word_start or i == 0 or raw[i - 1].isspace()
        if raw.startswith(self.syntax.line_comment, i) and word_start:
            return "line"
        return None

    def _read_block_comment(
        self, raw: str, i: int, comment: list[str], code: list[str], text: list[str]
    ) -> int:
        close = self.syntax.block_comment[1]
        end = raw.find(close, i)
        if end < 0:
            comment.append(raw[i:])
            return len(raw)
        comment.append(raw[i:end])
        self.in_block = False
        code.append(" ")
        text.append(" ")
        return end + len(close)

    def _read_string(self, raw: str, i: int, code: list[str], text: list[str]) -> int:
        quote = self.open_quote
        if raw.startswith(quote, i):
            self.open_quote = None
            code.append(quote)
            text.append(quote)
            return i + len(quote)
        if raw[i] == ESCAPE and i + 1 < len(raw):
            code.append("  ")
            text.append(raw[i : i + 2])
            return i + 2
        code.append(" ")
        text.append(raw[i])
        return i + 1


def split_source(source: str, syntax: Syntax) -> list[SourceLine]:
    """Every line of ``source``, numbered from 1."""
    scanner = _Scanner(syntax)
    return [scanner.split(number, raw) for number, raw in enumerate(source.splitlines(), 1)]
