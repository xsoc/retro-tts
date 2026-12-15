import unittest

from standards_lint.duplication import find_duplicates
from standards_lint.languages import PYTHON
from standards_lint.source import split_source

BODY = "".join(f"value_{n} = compute_something_long(alpha_{n}, beta_{n})\n" for n in range(6))


def dupes(files, allowed=lambda path, line: False, **limits):
    parsed = [(path, split_source(text, PYTHON.syntax)) for path, text in files]
    return [(f.path, f.line, f.message) for f in find_duplicates(parsed, allowed, **limits)]


class DuplicationTest(unittest.TestCase):
    def test_reports_the_copy_once_pointing_at_the_first(self):
        found = dupes([("a.py", BODY), ("b.py", "x = 1\n" + BODY + BODY[:60])])
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][:2], ("b.py", 2))
        self.assertIn("a.py:1", found[0][2])

    def test_whitespace_and_comments_do_not_hide_a_copy(self):
        spaced = BODY.replace(" = ", "   =   ").replace("\n", "  # note\n")
        self.assertEqual(len(dupes([("a.py", BODY), ("b.py", spaced)])), 1)

    def test_short_runs_are_ignored(self):
        self.assertEqual(dupes([("a.py", BODY), ("b.py", BODY)], min_chars=10_000), [])
        self.assertEqual(dupes([("a.py", BODY), ("b.py", BODY)], run_lines=7), [])

    def test_copy_in_the_same_file_counts(self):
        self.assertEqual([f[:2] for f in dupes([("a.py", BODY + "\n" + BODY)])], [("a.py", 8)])

    def test_linked_allow_flag_exempts_the_run(self):
        self.assertEqual(
            dupes([("a.py", BODY), ("b.py", BODY)], allowed=lambda path, line: path == "b.py"), []
        )


if __name__ == "__main__":
    unittest.main()
