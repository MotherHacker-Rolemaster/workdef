"""Validation rules of `spec/SPEC.md` section 5.

Each rule is a function that takes the package directory and returns the coded errors it found.
None is implemented yet.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Error:
    code: str
    message: str


Rule = Callable[[Path], list[Error]]

RULES: tuple[Rule, ...] = ()
