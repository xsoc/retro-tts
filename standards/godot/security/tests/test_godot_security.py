import unittest

from godot_security import check_data_to_code, check_presets
from project_lint import GDSCRIPT
from standards_lint.comments import CommentRule
from standards_lint.source import split_source


def kinds(text):
    lines = split_source(text, GDSCRIPT.syntax)
    allowed = CommentRule("x.gd", lines, GDSCRIPT.suppressions).allowed
    return [f.check for f in check_data_to_code("x.gd", lines, allowed)]


class DataToCodeTest(unittest.TestCase):
    def test_flags_unsafe_calls(self):
        self.assertEqual(
            kinds("var v = str_to_var(text)\nvar e := Expression.new()\n"),
            ["unsafe-call", "unsafe-call"],
        )

    def test_process_calls_need_a_literal_program_that_runs_no_code(self):
        self.assertEqual(kinds('OS.execute("git", ["-C", root, "log"], out)\n'), [])
        self.assertEqual(kinds("OS.execute(program, args)\n"), ["unsafe-call"])
        self.assertEqual(kinds('OS.create_process("/bin/sh", ["-c", cmd])\n'), ["unsafe-call"])

    def test_calls_in_strings_and_comments_are_not_calls(self):
        self.assertEqual(kinds('var s := "str_to_var(x)"  # OS.execute(a)\n'), [])

    def test_flags_loads_from_user_paths(self):
        self.assertEqual(kinds('var r = load("user://save.tres")\n'), ["outside-load"])
        text = (
            'const SAVE := "user://saves/"\nfunc f():\n\tvar r = ResourceLoader.load(SAVE + name)\n'
        )
        self.assertEqual(kinds(text), ["outside-load"])

    def test_res_and_dynamic_paths_pass(self):
        text = 'const ART := "res://art/"\nfunc f(p):\n\tload(ART + "a.png")\n\tload(p)\n'
        self.assertEqual(kinds(text), [])

    def test_allow_needs_an_issue_link(self):
        self.assertEqual(kinds("OS.shell_open(u)  # lint-allow: unsafe-call #12\n"), [])
        self.assertEqual(kinds("OS.shell_open(u)  # lint-allow: unsafe-call\n"), ["unsafe-call"])


PRESETS = """[preset.0]

name="macOS"
exclude_filter="tests/*, tools/*"
script_encryption_key=""

[preset.0.options]

codesign/apple_id_password="hunter2"
"""


class PresetTest(unittest.TestCase):
    def test_flags_saved_secrets_and_missing_excludes(self):
        found = [
            (f.check, f.line) for f in check_presets(PRESETS, ["tests/*", "tools/*", "docs/*"])
        ]
        self.assertEqual(found, [("preset-exclude", 4), ("preset-secret", 9)])

    def test_clean_presets_pass(self):
        clean = PRESETS.replace('"hunter2"', '""').replace("tools/*", "tools/*, docs/*")
        self.assertEqual(check_presets(clean, ["tests/*", "tools/*", "docs/*"]), [])


if __name__ == "__main__":
    unittest.main()
