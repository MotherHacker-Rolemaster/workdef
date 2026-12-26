"""The registry of rules, and the packages of this repository."""

from __future__ import annotations

from pathlib import Path

import pytest

from workdef import rules
from workdef.validator import validate

REPOSITORY = Path(__file__).resolve().parents[1]
PACKAGES = sorted(
    path.parent for top in ("examples", "templates", "conformance/valid") for path in (REPOSITORY / top).rglob("manifest.yaml")
)


def test_numbers_and_codes_are_those_of_the_review():
    assert {entry.number: set(entry.codes) for entry in rules.RULES if entry.number <= 9} == {
        1: {"missing-mission-md", "missing-campaign-md", "missing-objective"},
        2: {"missing-manifest", "invalid-yaml", "missing-name"},
        3: {"invalid-kind"},
        4: {"missing-reference"},
        5: {"reference-escapes-root"},
        6: {"schema-violation"},
        7: {"unsupported-spec-version"},
        8: {"invalid-mission"},
        9: {"duplicated-campaign-context"},
    }
    assert [entry.number for entry in rules.RULES] == sorted({entry.number for entry in rules.RULES})


def test_a_code_that_the_rule_does_not_declare_is_refused(tmp_path):
    entry = rules.Registered(3, ("invalid-kind",), lambda root: [rules.Error("other", "x")])
    with pytest.raises(AssertionError, match="other"):
        entry(tmp_path)


def test_the_repository_has_packages():
    names = {path.relative_to(REPOSITORY).as_posix() for path in PACKAGES}
    assert {
        "examples/partner-intelligence-campaign",
        "examples/partner-intelligence-campaign/missions/weekly-twitter-links-report",
        "templates/starter",
        "templates/starter-campaign",
        "conformance/valid/minimal",
    } <= names


@pytest.mark.parametrize("package", PACKAGES, ids=lambda path: path.name)
def test_package_of_the_repository_has_no_errors(package):
    assert validate(package).errors == ()
