"""Rule 9: a nested mission does not carry campaign context directories."""

from __future__ import annotations

import pytest

from packages import build, campaign, codes, mission
from workdef.cli import main

CONTEXT = ["context", "stakeholders", "sites", "reference"]


def test_standalone_mission_may_carry_them(tmp_path):
    assert codes(9, mission(tmp_path, files={f"{name}/": "" for name in CONTEXT})) == []


def test_campaign_may_carry_them_even_under_missions(tmp_path):
    outer = campaign(tmp_path, files={f"{name}/": "" for name in CONTEXT})
    inner = campaign(outer / "missions/inner", files={"context/": ""})
    assert codes(9, outer) == []
    assert codes(9, inner) == []


@pytest.mark.parametrize("name", CONTEXT)
def test_nested_mission_validated_from_its_own_directory(tmp_path, monkeypatch, capsys, name):
    root = campaign(tmp_path)
    inside = mission(root / "missions/x", files={f"{name}/": ""})
    assert codes(9, inside) == ["duplicated-campaign-context"]
    monkeypatch.chdir(inside)
    assert main(["validate", "."]) == 1
    assert "duplicated-campaign-context" in capsys.readouterr().out


def test_one_error_per_directory(tmp_path):
    inside = mission(campaign(tmp_path) / "missions/x", files={f"{name}/": "" for name in CONTEXT})
    assert codes(9, inside) == ["duplicated-campaign-context"] * 4


def test_other_case_and_plain_files_are_not_those_directories(tmp_path):
    inside = mission(campaign(tmp_path) / "missions/x", files={"Context/": "", "sites": "a file\n"})
    assert codes(9, inside) == []


@pytest.mark.parametrize("manifest", ["kind: campaign\na: [\n", "- a\n", None])
def test_skipped_when_the_manifest_cannot_be_read(tmp_path, manifest):
    inside = build(campaign(tmp_path) / "missions/x", {"context/": ""})
    if manifest is not None:
        build(inside, {"manifest.yaml": manifest})
    assert codes(9, inside) == []
