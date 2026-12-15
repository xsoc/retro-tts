import unittest

from gdscript_numbers import is_test_path, literal_value
from project_lint import GDSCRIPT
from standards_lint.comments import CommentRule
from standards_lint.source import split_source


def numbers(text, path="game/player.gd"):
    lines = split_source(text, GDSCRIPT.syntax)
    rule = CommentRule(path, lines, GDSCRIPT.suppressions)
    (check,) = GDSCRIPT.extra_checks
    return [(f.line, f.message) for f in check(path, lines, rule.allowed)]


class MagicNumberTest(unittest.TestCase):
    def test_flags_literals_in_function_bodies(self):
        text = "func _ready() -> void:\n\tvar speed := 7.5\n\tmove(speed * 3)\n"
        self.assertEqual([line for line, _ in numbers(text)], [2, 3])
        self.assertIn("7.5", numbers(text)[0][1])

    def test_plain_numbers_pass_in_any_sign_or_form(self):
        text = "func f() -> void:\n\tvar a := [0, 1, 2, -1, 0.5, 2.0, -0.5, 1_0 - 9]\n"
        self.assertEqual(numbers(text), [(2, "name 1_0, 9 as a const or @export in one place")])

    def test_script_level_declarations_name_their_values(self):
        text = (
            'const SPEED := 7.5\n@export var jump := 300.0\nvar table := {\n\t"a": 30,\n}\n'
            "enum Mode { A = 4 }\nstatic var count := 9\n"
        )
        self.assertEqual(numbers(text), [])

    def test_local_const_and_multiline_const_table_pass(self):
        text = "func f() -> void:\n\tconst LIMITS := [\n\t\t40,\n\t\t80,\n\t]\n\tuse(LIMITS[1])\n"
        self.assertEqual(numbers(text), [])

    def test_leaves_the_body_at_the_next_member(self):
        text = "func f() -> void:\n\tpass\nvar after := 30\nstatic func g() -> int:\n\treturn 12\n"
        self.assertEqual([line for line, _ in numbers(text)], [5])

    def test_inner_class_functions_count(self):
        text = "class Inner:\n\tvar size := 8\n\tfunc f() -> int:\n\t\treturn 16\n"
        self.assertEqual([line for line, _ in numbers(text)], [4])

    def test_numbers_in_names_strings_and_comments_pass(self):
        text = (
            'func f() -> void:\n\tvar v := Vector2(x, y)\n\t$Label2.text = "level '
            '5"  # 6 rows\n\tvar h := 0x0\n'
        )
        self.assertEqual(numbers(text), [])

    def test_tests_are_skipped(self):
        self.assertEqual(
            numbers("func test_a() -> void:\n\tassert_eq(f(), 42)\n", "tests/unit/test_a.gd"), []
        )
        self.assertTrue(is_test_path("tests/unit/test_a.gd"))
        self.assertFalse(is_test_path("game/tests_helper.gd"))

    def test_linked_allow_flag_exempts_the_line(self):
        text = (
            "func f() -> int:\n\treturn x ^ 0x9E3779B9  # golden-ratio hash step; "
            "lint-allow: magic-number #31\n"
        )
        self.assertEqual(numbers(text), [])

    def test_literal_values(self):
        self.assertEqual(literal_value("0xFF"), 255.0)
        self.assertEqual(literal_value("0b101"), 5.0)
        self.assertEqual(literal_value("1e-3"), 0.001)
        self.assertEqual(literal_value("5."), 5.0)


if __name__ == "__main__":
    unittest.main()
