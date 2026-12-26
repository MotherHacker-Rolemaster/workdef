"""Run the validation rules on a WorkDef package."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from workdef import rules


@dataclass(frozen=True)
class ValidationResult:
    path: Path
    rules_run: tuple[int, ...]
    errors: tuple[rules.Error, ...]

    @property
    def valid(self) -> bool:
        return not self.errors

    def summary(self) -> str:
        if not self.rules_run:
            return f"{self.path}: no rule is implemented yet - nothing was checked (not a PASS)"
        missing = [n for n in range(1, rules.SPEC_RULE_COUNT + 1) if n not in self.rules_run]
        not_checked = f"rules not checked: {_ranges(missing)}"
        if not self.valid:
            partial = f" (rules checked: {_ranges(self.rules_run)}; {not_checked})" if missing else ""
            lines = [f"{self.path}: FAIL{partial}"]
            lines += [f"  {error.code}: {error.message}" for error in self.errors]
            return "\n".join(lines)
        if missing:
            return f"{self.path}: no errors in rules {_ranges(self.rules_run)}; {not_checked} (not a PASS)"
        return f"{self.path}: PASS"


def _ranges(numbers: Iterable[int]) -> str:
    """(1, 2, 3, 5) as "1-3, 5"."""
    runs: list[list[int]] = []
    for number in sorted(numbers):
        if runs and number == runs[-1][1] + 1:
            runs[-1][1] = number
        else:
            runs.append([number, number])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in runs)


def validate(path: str | Path) -> ValidationResult:
    root = Path(path)
    errors = [error for rule in rules.RULES for error in rule(root)]
    numbers = tuple(rule.number for rule in rules.RULES)
    return ValidationResult(path=root, rules_run=numbers, errors=tuple(errors))
