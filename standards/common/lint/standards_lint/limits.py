"""Every tunable the project-rule lint uses, in one place (rubric rule 10).

Changing one is a change to the shared standards: one PR to the shared repo,
then each project picks it up through its pin bump.
"""

# Duplicated logic (rule 6): this many significant code lines in a row, with
# at least this many non-whitespace characters between them, standing in two
# places is a finding.
DUPLICATE_RUN_LINES = 6
DUPLICATE_MIN_CHARS = 160

# Magic numbers (rule 10), for languages whose standard linter has no such
# check: these values, in any sign or as int or float, may stand inline.
PLAIN_NUMBERS = frozenset({0.0, 0.5, 1.0, 2.0})
