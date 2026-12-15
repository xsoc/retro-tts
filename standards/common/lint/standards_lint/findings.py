"""What a check reports."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Finding:
    """One rule break at one line, printed as ``path:line: check (rule N): message``."""

    path: str
    line: int
    check: str
    rule: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.check} (rule {self.rule}): {self.message}"
