"""Godot security checks (security rubric rules S1, S3 and S4) for scan.sh.

No standard GDScript linter covers these, so the family keeps them here.

  unsafe-call     (S3) str_to_var, bytes_to_var_with_objects, Expression.new,
                  JavaScriptBridge.eval, OS.shell_open; OS.execute,
                  OS.execute_with_pipe and OS.create_process unless the program
                  is a string literal that isn't a shell or interpreter
  outside-load    (S3) load(), ResourceLoader.load() or load_threaded_request()
                  of a "user://" literal, or of a constant in the same file whose
                  value starts with "user://" or "/"
  preset-secret   (S1) export_presets.cfg holds a password, key or encryption key;
                  these come from the Keychain or the environment at export time
  preset-exclude  (S4) a preset's exclude_filter lacks a path from
                  standards/godot/security/export-exclude.txt

Paths it can't prove are the security reviewer's to judge. A genuine exception
takes `lint-allow: <check> #<issue>` on the line or in the comment block above.

Run by standards/common/security/scan.sh (godot), from the project root, with
standards/common/lint and standards/godot/lint on PYTHONPATH.
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Sequence
from typing import Callable

from project_lint import FAMILY_EXCLUDES, GDSCRIPT
from standards_lint import runner
from standards_lint.comments import CommentRule
from standards_lint.findings import Finding
from standards_lint.source import SourceLine, split_source

UNSAFE_CALL = re.compile(
    r"\b(?:str_to_var|bytes_to_var_with_objects|Expression\.new|JavaScriptBridge\.eval|OS\.shell_open)\s*\("
)
PROCESS_CALL = re.compile(r"\bOS\.(?:execute(?:_with_pipe)?|create_process)\s*\(\s*(\"[^\"]*\")?")
# Programs that treat their arguments as code, so literal arguments aren't enough.
INTERPRETERS = frozenset(
    {
        "sh",
        "bash",
        "zsh",
        "dash",
        "fish",
        "cmd",
        "cmd.exe",
        "powershell",
        "powershell.exe",
        "pwsh",
        "python",
        "python3",
        "node",
        "ruby",
        "perl",
        "osascript",
        "env",
        "open",
        "xdg-open",
    }
)
LOAD_CALL = re.compile(
    r"\b(?:ResourceLoader\.(?:load|load_threaded_request)|(?<![\w.])load)\s*\(([^,)]*)"
)
OUTSIDE_PATH_CONST = re.compile(r"^\s*const\s+(\w+)\s*(?::\s*\w+)?\s*:?=\s*\"(?:user://|/)")
CONSTANT_NAME = re.compile(r"\b[A-Z_][A-Z0-9_]*\b")

PRESETS_FILE = "export_presets.cfg"
EXCLUDE_LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "export-exclude.txt")
SECRET_KEY = re.compile(
    r"(?:password|passphrase|api_key|apple_id_password|script_encryption_key)\s*=\s*\"([^\"]*)\""
)
PRESET_HEADER = re.compile(r"^\[preset\.(\d+)\]\s*$")
PRESET_NAME = re.compile(r"^name\s*=\s*\"([^\"]*)\"")
EXCLUDE_FILTER = re.compile(r"^exclude_filter\s*=\s*\"([^\"]*)\"")

Allowed = Callable[[SourceLine, str], bool]


def check_data_to_code(path: str, lines: Sequence[SourceLine], allowed: Allowed) -> list[Finding]:
    outside = {m.group(1) for m in (OUTSIDE_PATH_CONST.match(line.text) for line in lines) if m}
    found: list[Finding] = []
    for line in lines:
        unsafe = bool(UNSAFE_CALL.search(line.code))
        for match in PROCESS_CALL.finditer(line.code):
            program = line.raw[match.start(1) + 1 : match.end(1) - 1] if match.group(1) else None
            if program is None or os.path.basename(program) in INTERPRETERS:
                unsafe = True
        if unsafe and not allowed(line, "unsafe-call"):
            found.append(
                Finding(
                    path,
                    line.number,
                    "unsafe-call",
                    "S3",
                    "this call can turn data into code; keep it off anything a player or "
                    "file can supply",
                )
            )
        for match in LOAD_CALL.finditer(line.code):
            argument = line.raw[match.start(1) : match.end(1)]
            if (
                '"user://' in argument or set(CONSTANT_NAME.findall(argument)) & outside
            ) and not allowed(line, "outside-load"):
                found.append(
                    Finding(
                        path,
                        line.number,
                        "outside-load",
                        "S3",
                        "a resource loaded from outside res:// can run code; use JSON or "
                        "ConfigFile",
                    )
                )
    return found


def required_excludes(text: str) -> list[str]:
    return [
        entry for entry in (line.split("#", 1)[0].strip() for line in text.splitlines()) if entry
    ]


def check_presets(text: str, required: Sequence[str], path: str = PRESETS_FILE) -> list[Finding]:
    found: list[Finding] = []
    preset_line, preset_name = 0, ""
    for number, raw in enumerate(text.splitlines(), 1):
        if PRESET_HEADER.match(raw):
            preset_line, preset_name = number, ""
            continue
        name = PRESET_NAME.match(raw)
        if name and preset_line:
            preset_name = name.group(1)
        secret = SECRET_KEY.search(raw)
        if secret and secret.group(1):
            found.append(
                Finding(
                    path,
                    number,
                    "preset-secret",
                    "S1",
                    "a password or key is saved in the presets; supply it from the Keychain "
                    "or environment",
                )
            )
        exclude = EXCLUDE_FILTER.match(raw)
        if exclude and preset_line:
            have = {entry.strip() for entry in exclude.group(1).split(",") if entry.strip()}
            missing = [entry for entry in required if entry not in have]
            if missing:
                found.append(
                    Finding(
                        path,
                        number,
                        "preset-exclude",
                        "S4",
                        f"preset {preset_name or preset_line} doesn't exclude {', '.join(missing)}",
                    )
                )
    return found


def main(root: str = ".") -> int:
    found: list[Finding] = []
    prefixes = runner.excluded_prefixes(root, FAMILY_EXCLUDES)
    for path in runner.project_files(root):
        if not path.endswith(GDSCRIPT.extensions) or path.startswith(prefixes):
            continue
        with open(os.path.join(root, path), encoding="utf-8", errors="replace") as handle:
            lines = split_source(handle.read(), GDSCRIPT.syntax)
        found += check_data_to_code(
            path, lines, CommentRule(path, lines, GDSCRIPT.suppressions).allowed
        )
    presets = os.path.join(root, PRESETS_FILE)
    if os.path.isfile(presets):
        with open(EXCLUDE_LIST, encoding="utf-8") as handle:
            required = required_excludes(handle.read())
        with open(presets, encoding="utf-8") as handle:
            found += check_presets(handle.read(), required)
    for finding in sorted(found):
        print(finding)
    if found:
        print(f"Godot security: {len(found)} finding(s); see standards/common/security-rubric.md")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
