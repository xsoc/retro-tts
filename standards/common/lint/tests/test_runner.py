import os
import subprocess
import tempfile
import unittest

from standards_lint import runner
from standards_lint.languages import COMMON_LANGUAGES


def write(root, path, text):
    full = os.path.join(root, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as handle:
        handle.write(text)


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        subprocess.run(["git", "init", "-q", self.root], check=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_lists_project_files_but_not_ignored_ones(self):
        write(self.root, ".gitignore", "build/\n")
        write(self.root, "tools/a.py", "x = 1\n")
        write(self.root, "build/b.py", "x = 1\n")
        self.assertEqual(runner.project_files(self.root), [".gitignore", "tools/a.py"])

    def test_exclude_file_and_standards_copy_are_skipped(self):
        write(self.root, runner.EXCLUDE_FILE, "generated/  # written by the build\n")
        prefixes = runner.excluded_prefixes(self.root, ("addons/",))
        self.assertEqual(prefixes, ("standards/", "addons/", "generated/"))

    def test_lint_reports_sorted_findings_for_known_languages(self):
        write(self.root, "b.sh", "# TODO tidy\n")
        write(self.root, "a.py", "# HACK: skip\n")
        write(self.root, "notes.txt", "# TODO tidy\n")
        found = runner.lint(self.root, ["notes.txt", "b.sh", "a.py"], COMMON_LANGUAGES)
        self.assertEqual(
            [(f.path, f.check) for f in found], [("a.py", "hack-marker"), ("b.sh", "unlinked-todo")]
        )


if __name__ == "__main__":
    unittest.main()
