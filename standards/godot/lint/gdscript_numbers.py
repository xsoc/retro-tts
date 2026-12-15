"""Magic numbers in GDScript (rubric rule 10).

No standard GDScript linter has this check, so it lives in the Godot family's
project lint. Only literals inside function bodies count: a script-level
``const``, ``enum``, ``@export``, ``var`` or ``static var`` already names its
value in one place, and so does a ``const`` or ``enum`` inside a function, a
whole multi-line statement included. Tests are skipped, since expected values
are the point of a test. Anything else takes a name, or a linked
``# lint-allow: magic-number #12`` flag that the reviewer judges.
"""

from __future__ import annotations

import re
from typing import Callable

from standards_lint import limits
from standards_lint.findings import Finding
from standards_lint.source import SourceLine

CHECK = "magic-number"
TEST_DIRS = frozenset({"tests", "test"})

NUMBER = re.compile(
    r"(?<![\w.])("
    r"0[xX][0-9A-Fa-f_]+|0[bB][01_]+"
    r"|(?:\d[\d_]*)?\.\d[\d_]*(?:[eE][+-]?\d+)?"
    r"|\d[\d_]*\.?(?:[eE][+-]?\d+)?"
    r")(?![\w.])"
)
FUNCTION = re.compile(r"(?:static\s+)?func\b")
NAMING_STATEMENT = re.compile(r"(?:const|enum|static\s+var)\b|@export")
OPENERS = "([{"
CLOSERS = ")]}"


def literal_value(token: str) -> float:
    plain = token.replace("_", "")
    if plain[:2].lower() in ("0x", "0b"):
        return float(int(plain, 0))
    return float(plain)


def is_test_path(path: str) -> bool:
    return any(part in TEST_DIRS for part in path.replace("\\", "/").split("/")[:-1])


def _indent(raw: str) -> int:
    return len(raw) - len(raw.lstrip(" \t"))


def check_magic_numbers(
    path: str, lines: list[SourceLine], allowed: Callable[[SourceLine, str], bool]
) -> list[Finding]:
    if is_test_path(path):
        return []
    found: list[Finding] = []
    depth = 0
    function_indent: int | None = None
    exempt = True
    for line in lines:
        statement = line.code.strip()
        if not statement:
            continue
        if depth == 0:
            indent = _indent(line.raw)
            if function_indent is not None and indent <= function_indent:
                function_indent = None
            if FUNCTION.match(statement):
                function_indent = indent
                exempt = True
            else:
                exempt = function_indent is None or bool(NAMING_STATEMENT.match(statement))
        if not exempt and not allowed(line, CHECK):
            loose = [
                m.group(1)
                for m in NUMBER.finditer(line.code)
                if abs(literal_value(m.group(1))) not in limits.PLAIN_NUMBERS
            ]
            if loose:
                found.append(
                    Finding(
                        path,
                        line.number,
                        CHECK,
                        "10",
                        f"name {', '.join(loose)} as a const or @export in one place",
                    )
                )
        depth = max(
            0,
            depth
            + sum(line.code.count(c) for c in OPENERS)
            - sum(line.code.count(c) for c in CLOSERS),
        )
    return found
