"""Appendix A of `spec/SPEC.md` lists the error codes that `rules.RULES` declares."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import pytest

from workdef import rules

SPEC = (Path(__file__).resolve().parents[1] / "spec" / "SPEC.md").read_text(encoding="utf-8")
HEADING = "# Appendix A - Error codes"
HEADER = ["| Code | Rule | Meaning |", "|---|---|---|"]
ROW = re.compile(r"\| `([a-z0-9-]+)` \| (\d+) \| [^|]*[^| ][^|]* \|")

EMPTY_PLAN = next((line + "\n" for line in SPEC.split("\n") if line.startswith("| `empty-plan` |")), "")


def problems(spec: str) -> list[str]:
    """What is wrong with the table of the appendix: an empty list when nothing is."""
    lines = spec.split("\n")
    if HEADING not in lines:
        return ["there is no appendix"]
    section = []
    for line in lines[lines.index(HEADING) + 1 :]:
        if line.startswith("# "):
            break
        section.append(line)
    # Markdown also takes a row that is indented or has no first bar.
    table = [line for line in section if "|" in line]
    if table[:2] != HEADER:
        return ["there is no table"]
    if not table[2:]:
        return ["the table has no rows"]
    matches = [(line, ROW.fullmatch(line)) for line in table[2:]]
    wrong = [f"not a row: {line}" for line, match in matches if not match]
    listed = Counter((match[1], int(match[2])) for _, match in matches if match)
    declared = {(code, entry.number) for entry in rules.RULES for code in entry.codes}
    wrong += [f"repeated: {pair}" for pair, times in listed.items() if times > 1]
    wrong += [f"not in the table: {pair}" for pair in sorted(declared - set(listed))]
    wrong += [f"not in rules.py: {pair}" for pair in sorted(set(listed) - declared)]
    return wrong


def test_the_appendix_lists_the_codes_of_rules_py():
    assert problems(SPEC) == []


@pytest.mark.parametrize(
    "old, new, expected",
    [
        (EMPTY_PLAN, "", ["not in the table: ('empty-plan', 14)"]),
        (EMPTY_PLAN, EMPTY_PLAN + "| `other-code` | 14 | x |\n", ["not in rules.py: ('other-code', 14)"]),
        (EMPTY_PLAN, EMPTY_PLAN * 2, ["repeated: ('empty-plan', 14)"]),
        (
            "| `empty-plan` | 14 |",
            "| `empty-plan` | 13 |",
            ["not in the table: ('empty-plan', 14)", "not in rules.py: ('empty-plan', 13)"],
        ),
        (
            "| `empty-plan` | 14 |",
            "| empty-plan | 14 |",
            [f"not a row: {EMPTY_PLAN.strip().replace('`empty-plan`', 'empty-plan')}", "not in the table: ('empty-plan', 14)"],
        ),
        (
            EMPTY_PLAN,
            EMPTY_PLAN + "   | `ghost` | 14 | x |\n",
            ["not a row:    | `ghost` | 14 | x |"],
        ),
        (EMPTY_PLAN, EMPTY_PLAN + "`ghost` | 14 | x\n", ["not a row: `ghost` | 14 | x"]),
        ("|---|---|---|\n| `missing-mission-md`", "\n| `missing-mission-md`", ["there is no table"]),
        (HEADING, "# Appendix B", ["there is no appendix"]),
    ],
    ids=["row-removed", "row-added", "row-repeated", "wrong-rule", "malformed-row", "indented-row", "row-without-first-bar", "no-table", "no-appendix"],
)
def test_a_change_to_the_appendix_is_seen(old, new, expected):
    assert old and old in SPEC
    assert problems(SPEC.replace(old, new)) == expected


def test_a_table_without_rows_is_refused():
    assert problems("\n".join([HEADING, "", *HEADER, ""])) == ["the table has no rows"]
