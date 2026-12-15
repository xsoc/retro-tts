"""The languages a family lints, and the ones every family shares."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .findings import Finding
from .source import SourceLine, Syntax

# A family-only check: (path, lines, allowed) -> findings. ``allowed(line,
# check)`` says whether a linked ``lint-allow`` flag exempts that line.
ExtraCheck = Callable[[str, list[SourceLine], Callable[[SourceLine, str], bool]], list[Finding]]

# Every language marks a reviewed exception the same way; it must link an issue.
LINT_ALLOW = r"lint-allow:"


@dataclass(frozen=True)
class Language:
    """One language: its files, its syntax and how its suppressions look."""

    name: str
    extensions: tuple[str, ...]
    syntax: Syntax
    # Patterns (searched in the line's code and comment, never its strings)
    # that silence a warning or a check. Each needs a linked issue.
    suppressions: tuple[str, ...]
    extra_checks: tuple[ExtraCheck, ...] = ()


PYTHON = Language(
    name="python",
    extensions=(".py",),
    syntax=Syntax(
        line_comment="#",
        quotes=('"""', "'''", '"', "'"),
        multiline_quotes=('"""', "'''"),
    ),
    suppressions=(
        LINT_ALLOW,
        r"\bnoqa\b",
        r"\btype:\s*ignore\b",
        r"\bnosec\b",
        r"\bpragma:\s*no cover\b",
    ),
)

SHELL = Language(
    name="shell",
    extensions=(".sh", ".bash"),
    syntax=Syntax(
        line_comment="#",
        quotes=('"', "'"),
        multiline_quotes=('"', "'"),
        comment_needs_word_start=True,
    ),
    suppressions=(LINT_ALLOW, r"\bshellcheck\s+disable="),
)

# Tooling languages every repo has; each family lints them beside its own.
COMMON_LANGUAGES = (PYTHON, SHELL)
