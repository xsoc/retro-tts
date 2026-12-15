"""Checks that every scanner ignore entry links an issue (security rubric, suppressions).

  .gitleaksignore   each fingerprint line has a link in the comment lines
                    right above it (gitleaks reads the whole line as the
                    fingerprint, so the link can't share it)
  osv-scanner.toml  each [[IgnoredVulns]] entry's reason has a link

Run by standards/common/security/scan.sh from the project root. The judge
confirms each linked issue is real and open. Python 3.9 standard library only.
"""

from __future__ import annotations

import os
import re
import sys

# The same link forms as the comment rule: #12, owner/repo#12, GH-12 or a URL.
LINK = re.compile(r"(?:(?<![\w#&])#\d+\b|\b[\w.-]+/[\w.-]+#\d+\b|\bGH-\d+\b|https?://\S+)")
REASON = re.compile(r"^\s*reason\s*=\s*(['\"])(.*)\1\s*$")


def gitleaks_ignore_problems(text: str, path: str = ".gitleaksignore") -> list[str]:
    problems = []
    comments: list[str] = []
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            comments = []
        elif line.startswith("#"):
            comments.append(line)
        else:
            if not any(LINK.search(c) for c in comments):
                problems.append(
                    f"{path}:{number}: ignored secret has no linked issue in the comment above it"
                )
            comments = []
    return problems


def osv_ignore_problems(text: str, path: str = "osv-scanner.toml") -> list[str]:
    problems = []
    entry_line = 0
    has_link = True
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if line.startswith("[[") or line.startswith("["):
            if entry_line and not has_link:
                problems.append(
                    f"{path}:{entry_line}: ignored advisory's reason has no linked issue"
                )
            entry_line = number if line == "[[IgnoredVulns]]" else 0
            has_link = False
            continue
        match = REASON.match(line)
        if entry_line and match and LINK.search(match.group(2)):
            has_link = True
    if entry_line and not has_link:
        problems.append(f"{path}:{entry_line}: ignored advisory's reason has no linked issue")
    return problems


def main(root: str = ".") -> int:
    problems = []
    checks = (
        (".gitleaksignore", gitleaks_ignore_problems),
        ("osv-scanner.toml", osv_ignore_problems),
    )
    for name, check in checks:
        path = os.path.join(root, name)
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as handle:
                problems += check(handle.read(), name)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
