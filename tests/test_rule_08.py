"""Rule 8: every mission listed by a campaign lies under missions/ and is valid as a mission."""

from __future__ import annotations

import pytest

from packages import OBJECTIVE, build, campaign, codes, mission, rule
from workdef import rules
from workdef.cli import main


def test_campaign_with_valid_missions_passes(tmp_path):
    root = campaign(tmp_path, "missions: [missions/a, ./missions/group/b/]\n")
    mission(root / "missions/a")
    mission(root / "missions/group/b")
    mission(root / "missions/unlisted", "kind: nonsense\n")
    assert codes(8, root) == []


def test_missions_of_a_mission_are_not_checked_by_rule_8(tmp_path):
    assert codes(8, mission(tmp_path, "missions: [elsewhere]\n")) == []


def test_errors_inside_a_mission_keep_their_codes_and_name_it(tmp_path):
    root = campaign(tmp_path, "missions: [missions/a]\n")
    mission(root / "missions/a", "kind: nonsense\nspec_version: '9'\n")
    errors = rule(8)(root)
    assert [error.code for error in errors] == ["invalid-mission", "invalid-kind", "unsupported-spec-version"]
    assert all("missions/a" in error.message for error in errors)
    assert [error.rule for error in errors] == [8, 3, 7]


def test_one_invalid_mission_per_failing_mission(tmp_path):
    root = campaign(tmp_path, "missions: [missions/a, missions/a/, missions/b]\n")
    build(root / "missions/a", {"manifest.yaml": "name: a\n"})
    build(root / "missions/b", {"mission.md": OBJECTIVE})
    assert codes(8, root) == ["invalid-mission", "missing-mission-md", "invalid-mission", "missing-manifest"]


@pytest.mark.parametrize(
    "entry",
    [
        "other/a",
        "missions",
        "missions/..",
        "missions/../other/a",
        "/x",
        "C:/x",
        "../a",
        "missions\\a",
        "missions/none",
        "Missions/a",
        "missions/file.md",
    ],
)
def test_entry_that_is_not_a_directory_under_missions(tmp_path, entry):
    root = campaign(tmp_path, f"missions: ['{entry}']\n", {"missions/file.md": "x\n"})
    mission(root / "missions/a")
    mission(root / "other/a")
    assert codes(8, root) == ["invalid-mission"]


def test_entry_that_is_a_campaign(tmp_path):
    root = campaign(tmp_path, "missions: [missions/a]\n")
    campaign(root / "missions/a")
    assert codes(8, root) == ["invalid-mission"]


@pytest.mark.parametrize("manifest", ["missions: ['', 5, ~]\n", "missions: missions/a\n", ""])
def test_entries_that_name_no_mission(tmp_path, manifest):
    assert codes(8, campaign(tmp_path, manifest)) == []


def test_every_rule_registered_for_a_mission_runs_on_it(tmp_path, monkeypatch):
    seen = []

    def check(root):
        seen.append(root.name)
        return [rules.Error("fake-code", "fake")]

    def campaign_only(root):
        raise AssertionError("a rule for campaigns ran on a mission")

    monkeypatch.setattr(
        rules,
        "RULES",
        rules.RULES
        + (
            rules.Registered(10, ("fake-code",), check),
            rules.Registered(15, (), campaign_only, for_missions=False),
        ),
    )
    root = campaign(tmp_path, "missions: [missions/a, missions/b]\n")
    mission(root / "missions/a")
    mission(root / "missions/b")
    errors = rule(8)(root)
    assert [error.code for error in errors] == ["invalid-mission", "fake-code"] * 2
    assert seen == ["a", "b"]


@pytest.mark.parametrize("exists", [False, True])
def test_a_name_from_the_package_cannot_forge_a_line_of_output(tmp_path, capsys, exists):
    name = "a\u2028PASS" if exists else "a\nPASS\x1b[31m"
    escaped = name.encode("unicode_escape").decode("ascii")
    root = campaign(tmp_path, f'missions: ["missions/{escaped}"]\n')
    if exists:  # a name that a file system accepts, so that the errors inside are printed too
        mission(root / "missions" / name, "kind: nonsense\n")
    assert main(["validate", str(root)]) == 1
    out = capsys.readouterr().out
    assert "\x1b" not in out
    assert not [line for line in out.splitlines() if line.startswith("PASS")]
    # the header, then missing-reference and invalid-mission, or invalid-mission and invalid-kind
    assert len(out.splitlines()) == 3
