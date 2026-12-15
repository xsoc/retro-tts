import unittest

from check_ignores import gitleaks_ignore_problems, osv_ignore_problems


class GitleaksIgnoreTest(unittest.TestCase):
    def test_entry_needs_a_link_above_it(self):
        text = (
            "# test fixture key, see #8\nabc123:tests/key.pem:private-key:1\n\n"
            "def456:a.py:generic-api-key:3\n"
        )
        self.assertEqual(
            gitleaks_ignore_problems(text),
            [
                ".gitleaksignore:4: ignored secret has no linked issue in the comment above it",
            ],
        )

    def test_link_after_the_fingerprint_does_not_count(self):
        problems = gitleaks_ignore_problems("abc:a.py:rule:1 # owner/repo#3\n")
        self.assertEqual(len(problems), 1)


class OsvIgnoreTest(unittest.TestCase):
    def test_reason_needs_a_link(self):
        text = (
            '[[IgnoredVulns]]\nid = "GHSA-1"\nreason = "editor only: #41"\n\n'
            '[[IgnoredVulns]]\nid = "GHSA-2"\nreason = "not reachable"\n'
        )
        self.assertEqual(
            osv_ignore_problems(text),
            ["osv-scanner.toml:5: ignored advisory's reason has no linked issue"],
        )

    def test_other_tables_are_ignored(self):
        self.assertEqual(
            osv_ignore_problems('[[PackageOverrides]]\nname = "x"\nignore = true\n'), []
        )


if __name__ == "__main__":
    unittest.main()
