"""Run the validation rules on a WorkDef package."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from workdef import rules


@dataclass(frozen=True)
class ValidationResult:
    path: Path
    rules_run: int
    errors: tuple[rules.Error, ...]

    @property
    def valid(self) -> bool:
        return not self.errors

    def summary(self) -> str:
        if not self.rules_run:
            return f"{self.path}: no rule is implemented yet - nothing was checked (not a PASS)"
        if self.valid:
            return f"{self.path}: PASS"
        lines = [f"{self.path}: FAIL"]
        lines += [f"  {error.code}: {error.message}" for error in self.errors]
        return "\n".join(lines)


def validate(path: str | Path) -> ValidationResult:
    root = Path(path)
    errors = [error for rule in rules.RULES for error in rule(root)]
    return ValidationResult(path=root, rules_run=len(rules.RULES), errors=tuple(errors))
