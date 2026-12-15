"""The comment rule (rubric rules 2, 11 and 12) and linked exceptions.

The lint finds the obvious cases only. Whether a comment justifies poor code,
and whether a linked issue is real and still open, stays with the reviewer
and the judge.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from re import Pattern

from .findings import Finding
from .source import SourceLine

# An issue in this repo (#12), in another repo (owner/repo#12, GH-12) or a URL.
LINK = re.compile(r"(?<![\w/&])#\d+\b|\b[\w.-]+/[\w.-]+#\d+\b|\bGH-\d+\b|https?://\S+")

# A comment that excuses code. A link doesn't save it: fix the code instead.
# Plain "a hack" is left out, because games use hacking as a mechanic.
EXCUSE = re.compile(
    r"\b(?:hacky|hackish|quick hack|ugly hack|dirty hack|hack(?:ed|ing)? around"
    r"|kludge\w*|band[- ]?aid|quick fix|dodgy"
    r"|for some reason|not sure why|no idea why|good enough|fix (?:this |it )?later"
    r"|just in case|silence (?:the |this )?warning|suppress(?:es|ing)? (?:the |this )?warning"
    r"|should(?:n't| not) be needed)\b",
    re.IGNORECASE,
)

# Markers that label a hack. Case matters: a game's HACK command is not one.
HACK_MARKER = re.compile(r"^[\s#/*!]*(?:XXX\b|HACK:)")

# Words that mark a comment about a bug or a gap the code works around: such a
# comment links its issue, or the bug report it waits on, in its comment block.
BUG = re.compile(
    r"\b(?:work[- ]?arounds?|worked around|working around|stop-?gap"
    r"|(?<!look )(?<!looks )(?<!looking )(?<!of )for now"
    r"|known (?:issue|bug|limitation)|temporary (?:fix|hack|workaround|solution|measure)"
    r"|temporarily (?:disabled?|skip\w*|removed?)"
    r"|(?:engine|upstream|compiler|toolchain|godot|swift|xcode|gbdk|sdk|driver|os) bugs?"
    r"|until\b[^.;]{0,60}?\b"
    r"(?:is fixed|gets fixed|fix(?:es)? (?:it|this)|supports?|adds? support))\b",
    re.IGNORECASE,
)

# Words that mark a missing feature. A note on how the engine works by design
# needs no link, so a block that says "by design" is left alone.
GAP = re.compile(
    r"\b(?:(?:is|are|isn't|aren't|not) (?:yet )?supported|(?:is|are) unsupported"
    r"|(?:doesn't|does not|don't|do not|can't|cannot) (?:yet )?support"
    r"|(?:no|lacks?) (?:native |built-in )?support for"
    r"|missing (?:feature|api|support)|not (?:yet )?implemented|not available yet)\b",
    re.IGNORECASE,
)
# The marker that opens a comment line, so a phrase can run on to the next line.
COMMENT_MARK = re.compile(r"^[\s#/*!-]+")
BY_DESIGN = re.compile(r"\bby design\b", re.IGNORECASE)


def _needs_link(text: str) -> bool:
    """True when a comment block's text is about a bug or a gap rather than the design."""
    return bool(BUG.search(text)) or (bool(GAP.search(text)) and not BY_DESIGN.search(text))


# To-do and fix-me markers name their issue or roadmap item: TODO(#12), TODO(owner/repo#12),
# TODO(https://...) or TODO(roadmap: item).
TODO = re.compile(r"\b(?:TODO|FIXME)\b")
TODO_WITH_REF = re.compile(
    r"(?:TODO|FIXME)\((?:#\d+|[\w.-]+/[\w.-]+#\d+|https?://[^)\s]+|roadmap: [^)]+)\)"
)

ALLOW = re.compile(r"lint-allow:\s*([a-z-]+)")


def comment_blocks(lines: Sequence[SourceLine]) -> dict[int, list[SourceLine]]:
    """Each commented line's block, by line number.

    A block is a run of commented lines; a line with code starts a new block,
    so a trailing comment belongs with the comment-only lines under it.
    """
    blocks: dict[int, list[SourceLine]] = {}
    current: list[SourceLine] = []
    for line in lines:
        if not line.comment.strip():
            current = []
            continue
        if line.has_code or not current:
            current = []
        current.append(line)
        blocks[line.number] = current
    return blocks


def _has_link(block: Sequence[SourceLine] | None) -> bool:
    return bool(block) and any(LINK.search(line.comment) for line in block)


class CommentRule:
    """Runs the comment rule over one file and answers which exceptions it allows."""

    def __init__(self, path: str, lines: Sequence[SourceLine], suppressions: Sequence[str]) -> None:
        self.path = path
        self.lines = list(lines)
        self.blocks = comment_blocks(self.lines)
        self.suppressions: list[Pattern[str]] = [re.compile(p) for p in suppressions]

    def _is_linked(self, line: SourceLine) -> bool:
        """A link in the line's own comment block, or in the comment-only block right above it."""
        if _has_link(self.blocks.get(line.number)):
            return True
        above = self.blocks.get(line.number - 1)
        return bool(above) and not above[-1].has_code and line.has_code and _has_link(above)

    def allowed(self, line: SourceLine, check: str) -> bool:
        """True when a linked ``lint-allow: <check> #N`` flag covers this line."""
        return check in ALLOW.findall(line.comment) and self._is_linked(line)

    def findings(self) -> list[Finding]:
        found: list[Finding] = []
        reported_blocks = set()
        for line in self.lines:
            comment = line.comment
            if comment.strip():
                found += self._line_findings(line)
                block = self.blocks[line.number]
                if id(block) not in reported_blocks:
                    reported_blocks.add(id(block))
                    block_text = " ".join(COMMENT_MARK.sub("", part.comment) for part in block)
                    if _needs_link(block_text) and not _has_link(block):
                        found.append(
                            self._finding(
                                line,
                                "unlinked-workaround",
                                "11",
                                "a comment about a bug or missing feature links its issue or "
                                "upstream bug",
                            )
                        )
            searchable = f"{line.code} {comment}"
            if any(p.search(searchable) for p in self.suppressions) and not self._is_linked(line):
                found.append(
                    self._finding(
                        line,
                        "unlinked-suppression",
                        "2",
                        "a suppression or lint-allow flag links the issue that explains it",
                    )
                )
        return found

    def _line_findings(self, line: SourceLine) -> list[Finding]:
        comment = line.comment
        found: list[Finding] = []
        if EXCUSE.search(comment):
            found.append(
                self._finding(
                    line, "excuse-comment", "11", "comment excuses the code; fix the code instead"
                )
            )
        if HACK_MARKER.search(comment):
            found.append(
                self._finding(
                    line, "hack-marker", "11", "XXX or HACK: marks a hack; fix it at the root"
                )
            )
        todos = len(TODO.findall(comment))
        if todos and todos != len(TODO_WITH_REF.findall(comment)):
            found.append(
                self._finding(
                    line,
                    "unlinked-todo",
                    "12",
                    "TODO or FIXME names its issue or roadmap item: TODO(#12) or "
                    "TODO(roadmap: item)",
                )
            )
        return found

    def _finding(self, line: SourceLine, check: str, rule: str, message: str) -> Finding:
        return Finding(self.path, line.number, check, rule, message)
