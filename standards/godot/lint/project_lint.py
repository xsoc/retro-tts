"""Godot family project lint: the project rules gdlint and gdformat don't cover.

Run by standards/godot/lint/run.sh from the project root, which puts
standards/common/lint and this folder on PYTHONPATH. Checks GDScript, Python
and shell for the comment rule and duplicated logic (standards/common/lint),
and GDScript for magic numbers (gdscript_numbers.py). Paths in the project's
lint-exclude.txt, and addons/ and .godot/, are skipped.
"""

from __future__ import annotations

import sys

from gdscript_numbers import check_magic_numbers
from standards_lint import runner
from standards_lint.languages import COMMON_LANGUAGES, LINT_ALLOW, Language
from standards_lint.source import Syntax

GDSCRIPT = Language(
    name="gdscript",
    extensions=(".gd",),
    syntax=Syntax(
        line_comment="#",
        quotes=('"""', "'''", '"', "'"),
        multiline_quotes=('"""', "'''"),
    ),
    suppressions=(LINT_ALLOW, r"@warning_ignore", r"\bgdlint\s*:\s*(?:disable|ignore)"),
    extra_checks=(check_magic_numbers,),
)
LANGUAGES = (GDSCRIPT,) + COMMON_LANGUAGES
FAMILY_EXCLUDES = ("addons/", ".godot/")

if __name__ == "__main__":
    sys.exit(runner.main(sys.argv[1:], LANGUAGES, FAMILY_EXCLUDES))
