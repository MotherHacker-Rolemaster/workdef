"""Rule 9: a nested mission does not carry campaign context directories."""

from __future__ import annotations

import pytest

from packages import campaign, codes, mission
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


def test_runs_when_the_mission_manifest_cannot_be_read(tmp_path):
    inside = mission(campaign(tmp_path) / "missions/x", "a: [\n", {"sites/": ""})
    assert codes(9, inside) == ["duplicated-campaign-context"]
