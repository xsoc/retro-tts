"""Duplicated logic (rubric rule 6): the same run of code lines in two places."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Callable

from . import limits
from .findings import Finding
from .source import SourceLine

_WHITESPACE = re.compile(r"\s+")
_SIGNIFICANT = re.compile(r"[A-Za-z0-9]")
CHECK = "duplicate"


@dataclass(frozen=True)
class _CodeLine:
    number: int
    key: str


def _significant(lines: Sequence[SourceLine]) -> list[_CodeLine]:
    """Code lines with a letter or digit, whitespace and comments removed."""
    out = []
    for line in lines:
        key = _WHITESPACE.sub("", line.text)
        if _SIGNIFICANT.search(key):
            out.append(_CodeLine(line.number, key))
    return out


def find_duplicates(
    files: Iterable[tuple[str, Sequence[SourceLine]]],
    allowed: Callable[[str, int], bool],
    run_lines: int = limits.DUPLICATE_RUN_LINES,
    min_chars: int = limits.DUPLICATE_MIN_CHARS,
) -> list[Finding]:
    """One finding per copied run, at the copy, pointing at the first place.

    ``files`` must all be one language. ``allowed(path, line)`` says whether a
    linked ``lint-allow: duplicate`` flag covers the run's first line.
    """
    places: dict[tuple[str, ...], list[tuple[str, int]]] = defaultdict(list)
    code: dict[str, list[_CodeLine]] = {}
    for path, lines in sorted(files, key=lambda item: item[0]):
        code[path] = _significant(lines)
        rows = code[path]
        for start in range(len(rows) - run_lines + 1):
            window = tuple(row.key for row in rows[start : start + run_lines])
            if sum(map(len, window)) >= min_chars:
                places[window].append((path, start))

    found: list[Finding] = []
    copied_starts = set()
    for where in places.values():
        first_path, first_start = where[0]
        for path, start in where[1:]:
            if path == first_path and start < first_start + run_lines:
                continue
            copied_starts.add((path, start, first_path, first_start))
    for path, start, first_path, first_start in sorted(copied_starts):
        if (path, start - 1, first_path, first_start - 1) in copied_starts:
            continue
        number = code[path][start].number
        if allowed(path, number):
            continue
        origin = code[first_path][first_start].number
        found.append(
            Finding(
                path,
                number,
                CHECK,
                "6",
                f"{run_lines}+ lines also at {first_path}:{origin}; share one helper",
            )
        )
    return found
