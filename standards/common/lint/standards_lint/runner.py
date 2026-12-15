"""Finds a project's files, runs every check and reports what it found."""

from __future__ import annotations

import os
import subprocess
import sys
from collections import defaultdict
from collections.abc import Iterable, Sequence

from .comments import CommentRule
from .duplication import CHECK as DUPLICATE
from .duplication import find_duplicates
from .findings import Finding
from .languages import Language
from .source import SourceLine, split_source

# A project lists paths the lint skips (generated or third-party code), one
# path prefix per line, in this file at its root. Reviewers check every entry.
EXCLUDE_FILE = "lint-exclude.txt"
# The shared standards copy is linted in the shared repo, not in each project.
ALWAYS_EXCLUDED = ("standards/",)


def project_files(root: str) -> list[str]:
    """Tracked and new files that git doesn't ignore, relative to ``root``."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        check=True,
        capture_output=True,
    ).stdout.decode("utf-8")
    return sorted(path for path in listed.split("\0") if path)


def excluded_prefixes(root: str, family_excludes: Sequence[str]) -> tuple[str, ...]:
    prefixes = list(ALWAYS_EXCLUDED) + list(family_excludes)
    exclude_file = os.path.join(root, EXCLUDE_FILE)
    if os.path.isfile(exclude_file):
        with open(exclude_file, encoding="utf-8") as handle:
            for line in handle:
                entry = line.split("#", 1)[0].strip()
                if entry:
                    prefixes.append(entry)
    return tuple(prefixes)


def language_for(path: str, languages: Sequence[Language]) -> Language | None:
    return next((lang for lang in languages if path.endswith(lang.extensions)), None)


def lint(root: str, paths: Iterable[str], languages: Sequence[Language]) -> list[Finding]:
    """Every finding in ``paths`` (relative to ``root``)."""
    found: list[Finding] = []
    rules: dict[str, CommentRule] = {}
    numbered: dict[str, dict[int, SourceLine]] = {}
    by_language: dict[str, list[tuple[str, list[SourceLine]]]] = defaultdict(list)
    for path in paths:
        language = language_for(path, languages)
        if language is None:
            continue
        with open(os.path.join(root, path), encoding="utf-8", errors="replace") as handle:
            lines = split_source(handle.read(), language.syntax)
        rule = CommentRule(path, lines, language.suppressions)
        rules[path] = rule
        numbered[path] = {line.number: line for line in lines}
        by_language[language.name].append((path, lines))
        found += rule.findings()
        for check in language.extra_checks:
            found += check(path, lines, rule.allowed)

    def duplicate_allowed(path: str, number: int) -> bool:
        return rules[path].allowed(numbered[path][number], DUPLICATE)

    for files in by_language.values():
        found += find_duplicates(files, duplicate_allowed)
    return sorted(found)


def main(
    argv: Sequence[str], languages: Sequence[Language], family_excludes: Sequence[str] = ()
) -> int:
    """Lints the files named in ``argv``, or the whole project from the current directory."""
    root = os.getcwd()
    if argv:
        paths = [os.path.relpath(os.path.abspath(path), root) for path in argv]
    else:
        prefixes = excluded_prefixes(root, family_excludes)
        paths = [path for path in project_files(root) if not path.startswith(prefixes)]
    findings = lint(root, paths, languages)
    for finding in findings:
        print(finding)
    if findings:
        print(
            f"project lint: {len(findings)} finding(s); see standards/common/rubric.md",
            file=sys.stderr,
        )
        return 1
    return 0
