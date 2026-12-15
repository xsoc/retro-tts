import unittest

from standards_lint.languages import PYTHON, SHELL
from standards_lint.source import Syntax, split_source

C_LIKE = Syntax(
    line_comment="//", block_comment=("/*", "*/"), quotes=('"""', '"'), multiline_quotes=('"""',)
)


class SplitSourceTest(unittest.TestCase):
    def test_splits_code_and_comment(self):
        (line,) = split_source("x = 3  # three\n", PYTHON.syntax)
        self.assertEqual(line.code.rstrip(), "x = 3")
        self.assertEqual(line.comment, " three")

    def test_blanks_strings_but_keeps_columns(self):
        (line,) = split_source('s = "a # 5" + b\n', PYTHON.syntax)
        self.assertEqual(line.code, 's = "     " + b')
        self.assertEqual(line.text, 's = "a # 5" + b')
        self.assertEqual(line.comment, "")

    def test_escaped_quote_stays_inside_string(self):
        (line,) = split_source('s = "a \\" # b"  # real\n', PYTHON.syntax)
        self.assertEqual(line.comment, " real")

    def test_triple_quoted_string_spans_lines(self):
        lines = split_source('d = """\n# not a comment 42\n"""\n', PYTHON.syntax)
        self.assertEqual([line.comment for line in lines], ["", "", ""])
        self.assertNotIn("42", lines[1].code)

    def test_single_quoted_string_ends_at_line_end(self):
        lines = split_source('s = "open\nx = 1  # c\n', PYTHON.syntax)
        self.assertEqual(lines[1].comment, " c")

    def test_block_comment_spans_lines(self):
        lines = split_source("a /* one\ntwo */ b // three\n", C_LIKE)
        self.assertEqual(lines[0].comment, " one")
        self.assertEqual(lines[1].comment, "two   three")
        self.assertEqual(lines[1].code.strip(), "b")

    def test_shell_hash_inside_word_is_code(self):
        (line,) = split_source('echo "${#items[@]}" $# # count\n', SHELL.syntax)
        self.assertEqual(line.comment, " count")
        self.assertIn("$#", line.code)


if __name__ == "__main__":
    unittest.main()
