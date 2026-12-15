"""Project-rule lint shared by every language family.

Standard linters and formatters (gdlint, gdformat, clang-tidy, SwiftLint,
swift-format, ruff, shfmt, shellcheck) cover everything they can. This package
covers only the project rules no standard tool checks:

- comment rule (rubric rules 2, 11 and 12): no comment that excuses poor code,
  a comment that explains a workaround or limitation links its issue, a TODO
  or FIXME names its issue or roadmap item, and every suppression links an
  issue;
- duplicated logic (rubric rule 6).

Each family's ``lint/project_lint.py`` picks the languages it lints and adds
any family-only check (the Godot family adds magic numbers, rule 10).
Python 3.9+ standard library only, so it runs on the Mac's system python3.
"""
