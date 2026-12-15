import unittest

from standards_lint.comments import CommentRule, comment_blocks
from standards_lint.languages import PYTHON
from standards_lint.source import split_source


def checks(text, suppressions=PYTHON.suppressions):
    lines = split_source(text, PYTHON.syntax)
    return [(f.check, f.line) for f in CommentRule("x.py", lines, suppressions).findings()]


class ExcuseCommentTest(unittest.TestCase):
    def test_flags_excuses_even_with_a_link(self):
        self.assertEqual(checks("x = 1  # quick fix, see #12\n"), [("excuse-comment", 1)])
        self.assertEqual(checks("# for some reason this needs a sleep\n"), [("excuse-comment", 1)])

    def test_explaining_comments_pass(self):
        self.assertEqual(checks("# Keeps the save atomic: write, then rename.\nsave()\n"), [])

    def test_hack_marker_is_case_sensitive(self):
        self.assertEqual(
            checks("# XXX remove\n# HACK: skip\n"), [("hack-marker", 1), ("hack-marker", 2)]
        )
        self.assertEqual(checks("# Runs the player's HACK command.\n"), [])

    def test_game_hacking_words_pass(self):
        self.assertEqual(checks("# The next time this hack opens, show a hack landing.\n"), [])
        self.assertEqual(checks("# dirty hack around the timer\n"), [("excuse-comment", 1)])


class WorkaroundCommentTest(unittest.TestCase):
    def test_workaround_needs_a_link_in_its_block(self):
        self.assertEqual(
            checks("# Workaround for the engine bug\nx = 1\n"), [("unlinked-workaround", 1)]
        )

    def test_link_anywhere_in_the_block_passes(self):
        text = "# Workaround for the import order\n# (godotengine/godot#98765).\nx = 1\n"
        self.assertEqual(checks(text), [])
        self.assertEqual(checks("# Known limitation of the format: no nesting. #44\n"), [])
        self.assertEqual(checks("# Known issue: https://example.com/bug/1\n"), [])

    def test_one_finding_per_block(self):
        self.assertEqual(checks("# workaround\n# for now\n"), [("unlinked-workaround", 1)])

    def test_phrase_split_across_lines_is_found(self):
        self.assertEqual(
            checks("# Skips the reload: an engine\n# bug drops the cache.\nx = 1\n"),
            [("unlinked-workaround", 1)],
        )

    def test_missing_features_need_a_link(self):
        self.assertEqual(
            checks("# Godot doesn't support nested popups yet.\n"), [("unlinked-workaround", 1)]
        )
        self.assertEqual(
            checks("# Wait until Godot supports this.\n"), [("unlinked-workaround", 1)]
        )
        self.assertEqual(checks("# Not yet supported on web, see #31.\n"), [])

    def test_notes_on_the_design_pass(self):
        self.assertEqual(checks("# Signals connect after _ready, so emit from here.\n"), [])
        self.assertEqual(checks("# Resources are shared between instances by default.\n"), [])
        self.assertEqual(checks("# Godot doesn't support multiple inheritance, by design.\n"), [])
        self.assertEqual(checks("# A limitation of tilemaps: one layer per cell.\n"), [])
        self.assertEqual(checks("# Unsupported property types are reported as errors.\n"), [])
        self.assertEqual(checks("# The scheme a search would look for now.\n"), [])

    def test_work_put_off_for_now_needs_a_link(self):
        self.assertEqual(
            checks("# Code-built boxes for now.\nx = 1\n"), [("unlinked-workaround", 1)]
        )

    def test_bug_words_need_a_link_even_with_by_design(self):
        self.assertEqual(
            checks("# By design the engine bug stays, so we work around it.\n"),
            [("unlinked-workaround", 1)],
        )

    def test_temporary_file_is_not_a_limitation(self):
        self.assertEqual(checks("# Writes a temporary file, then renames it.\n"), [])


class TodoTest(unittest.TestCase):
    def test_todo_names_its_issue_or_roadmap_item(self):
        self.assertEqual(checks("# TODO: tidy up\n"), [("unlinked-todo", 1)])
        self.assertEqual(checks("# FIXME #12\n"), [("unlinked-todo", 1)])
        self.assertEqual(checks("# TODO(#12): split the reader\n"), [])
        self.assertEqual(checks("# TODO(owner/repo#3) and FIXME(https://x.test/1)\n"), [])
        self.assertEqual(checks("# TODO(roadmap: CJK fonts)\n"), [])

    def test_every_todo_on_the_line_needs_a_reference(self):
        self.assertEqual(checks("# TODO(#1) then TODO later\n"), [("unlinked-todo", 1)])


class SuppressionTest(unittest.TestCase):
    def test_suppression_needs_a_link(self):
        self.assertEqual(checks("import x  # noqa\n"), [("unlinked-suppression", 1)])
        self.assertEqual(checks("import x  # noqa: F401 (#12)\n"), [])

    def test_link_in_the_comment_right_above_counts(self):
        self.assertEqual(checks("# Re-exported for plugins (#12).\nimport x  # noqa: F401\n"), [])

    def test_suppression_words_inside_strings_are_ignored(self):
        self.assertEqual(checks('s = "# noqa"\n'), [])

    def test_lint_allow_needs_a_link_to_count(self):
        lines = split_source(
            "x = 3  # lint-allow: magic-number #7\ny = 4  # lint-allow: magic-number\n",
            PYTHON.syntax,
        )
        rule = CommentRule("x.py", lines, PYTHON.suppressions)
        self.assertTrue(rule.allowed(lines[0], "magic-number"))
        self.assertFalse(rule.allowed(lines[1], "magic-number"))
        self.assertFalse(rule.allowed(lines[0], "duplicate"))
        self.assertEqual(
            [(f.check, f.line) for f in rule.findings()], [("unlinked-suppression", 2)]
        )


class CommentBlocksTest(unittest.TestCase):
    def test_code_line_starts_a_new_block(self):
        lines = split_source("# a\n# b\nx = 1  # c\n# d\n\n# e\n", PYTHON.syntax)
        blocks = comment_blocks(lines)
        self.assertEqual([line.number for line in blocks[1]], [1, 2])
        self.assertEqual([line.number for line in blocks[4]], [3, 4])
        self.assertEqual([line.number for line in blocks[6]], [6])


if __name__ == "__main__":
    unittest.main()
