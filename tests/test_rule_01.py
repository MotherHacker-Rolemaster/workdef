"""Rule 1: the root definition file exists, is not empty and has an Objective section."""

from __future__ import annotations

import pytest

from packages import OBJECTIVE, build, campaign, codes, mission


def test_mission_and_campaign_with_objective_pass(tmp_path):
    assert codes(1, mission(tmp_path / "m")) == []
    assert codes(1, campaign(tmp_path / "c")) == []


@pytest.mark.parametrize(
    "text",
    [
        "# Objective\n",
        "## OBJECTIVE\n",
        "## Objective ##\n",
        "   ## objective  \n",
        "```\ncode\n```\n## Objective\n",
        "```\n~~~\n```\n## Objective\n",
        "``` not a `fence`\n## Objective\n",
        "## Objective\r\n",
    ],
)
def test_objective_headings_accepted(tmp_path, text):
    assert codes(1, mission(tmp_path, files={"mission.md": text})) == []


@pytest.mark.parametrize(
    "text",
    [
        "",
        " \n\t\n",
        "# Title\n",
        "### Objective\n",
        "## Objectives\n",
        "##Objective\n",
        "Objective\n=========\n",
        "    ## Objective\n",
        "```\n## Objective\n```\n",
        "~~~~\n~~~\n## Objective\n~~~~\n",
        "````\n```\n## Objective\n````\n",
        "```md\n## Objective\n",
    ],
)
def test_no_objective_section(tmp_path, text):
    assert codes(1, mission(tmp_path, files={"mission.md": text})) == ["missing-objective"]


def test_bom_is_accepted(tmp_path):
    root = mission(tmp_path, files={"mission.md": b"\xef\xbb\xbf## Objective\n"})
    assert codes(1, root) == []


def test_file_that_is_not_utf8(tmp_path):
    root = mission(tmp_path, files={"mission.md": b"## Objective\n\xff\xfe\n"})
    assert codes(1, root) == ["missing-objective"]


def test_missing_mission_md(tmp_path):
    root = build(tmp_path, {"manifest.yaml": "name: m\n", "campaign.md": OBJECTIVE})
    assert codes(1, root) == ["missing-mission-md"]


def test_missing_campaign_md(tmp_path):
    root = build(tmp_path, {"manifest.yaml": "name: c\nkind: campaign\n", "mission.md": OBJECTIVE})
    assert codes(1, root) == ["missing-campaign-md"]


def test_file_name_is_case_sensitive(tmp_path):
    root = build(tmp_path, {"manifest.yaml": "name: m\n", "Mission.md": OBJECTIVE})
    assert codes(1, root) == ["missing-mission-md"]


@pytest.mark.parametrize("manifest", [None, "a: [\n", "- a\n", ""])
def test_unreadable_manifest_accepts_either_root_file(tmp_path, manifest):
    extra = {} if manifest is None else {"manifest.yaml": manifest}
    for name in ("campaign.md", "mission.md"):
        assert codes(1, build(tmp_path / name, {name: OBJECTIVE, **extra})) == []
    assert codes(1, build(tmp_path / "none", extra)) == ["missing-mission-md"]
    assert codes(1, build(tmp_path / "empty", {"campaign.md": "x", **extra})) == ["missing-objective"]
