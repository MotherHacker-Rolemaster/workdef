"""Rule 5: references stay within the outermost package root."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

from packages import OBJECTIVE, build, campaign, codes, mission
from workdef.cli import main


def nested(tmp_path, reference, name="missions/x"):
    root = campaign(tmp_path / "c", f"missions: [{name}]\n", {"stakeholders/cto.md": "cto\n"})
    return root, mission(root / name, f"variants: ['{reference}']\n")


def test_relative_reference_passes(tmp_path):
    root = mission(tmp_path, "variants: [./variants/v.md]\n", {"variants/v.md": "v\n"})
    assert codes(5, root) == []


def test_name_with_dots_is_not_upward(tmp_path):
    assert codes(5, mission(tmp_path, "variants: [variants/..v.md]\n")) == []


@pytest.mark.parametrize(
    "reference",
    ["/x", "//host/x", "C:/x", "C:x", "c:\\x", "../x", "variants/../variants/v.md", "variants/.."],
)
def test_escaping_a_standalone_package(tmp_path, reference):
    root = mission(tmp_path, f"variants: ['{reference}']\n", {"variants/v.md": "v\n"})
    assert codes(5, root) == ["reference-escapes-root"]
    assert codes(4, root) == []


def test_a_leading_slash_is_absolute_wherever_it_points(tmp_path):
    root = mission(tmp_path, "variants: [/variants/v.md]\n", {"variants/v.md": "v\n"})
    assert codes(5, root) == ["reference-escapes-root"]


@pytest.mark.parametrize("reference", ["variants/C:/x", "./C:/x", " /x", "variants/ /x", "variants//x"])
def test_a_later_part_is_never_read_as_absolute(tmp_path, reference):
    root = mission(tmp_path, f"variants: ['{reference}']\n", {"variants/v.md": "v\n"})
    assert codes(5, root) == []
    assert codes(4, root) == ["missing-reference"]


@pytest.mark.parametrize("reference", ["../../../../a\\b", "../../../../ab", "../../../C/sites"])
def test_nested_mission_cannot_leave_the_campaign_whatever_the_rest_says(tmp_path, reference):
    _, inside = nested(tmp_path, reference)
    assert codes(5, inside) == ["reference-escapes-root"]
    assert codes(4, inside) == []


@pytest.mark.parametrize("reference", ["..\\x", "\\x", "\\\\host\\x"])
def test_backslash_is_not_a_separator(tmp_path, reference):
    root = mission(tmp_path, f"variants: ['{reference}']\n")
    assert codes(5, root) == []
    assert codes(4, root) == ["missing-reference"]


def test_each_field_is_checked(tmp_path):
    root = mission(tmp_path, "tasks: [../a, {path: ../b}]\nbindings: [../c]\nmissions: [../d]\n")
    assert codes(5, root) == ["reference-escapes-root"] * 4


@pytest.mark.parametrize("name", ["missions/x", "missions/group/x"])
def test_nested_mission_may_reference_its_campaign_from_its_own_directory(tmp_path, monkeypatch, name):
    up = "../" * len(name.split("/"))
    root, inside = nested(tmp_path, up + "stakeholders/cto.md", name)
    assert codes(5, inside) == []
    assert codes(4, inside) == []
    monkeypatch.chdir(inside)
    assert main(["validate", "."]) == 0
    assert codes(8, root) == []


def test_nested_mission_cannot_leave_the_campaign(tmp_path):
    (tmp_path / "out.md").write_text("x", encoding="utf-8")
    _, inside = nested(tmp_path, "../../../out.md")
    assert codes(5, inside) == ["reference-escapes-root"]
    assert codes(4, inside) == []


def test_upward_parts_after_a_part_that_does_not_exist_are_counted(tmp_path):
    # The first `..` cancels `nope`; the others are followed from the mission.
    _, outside = nested(tmp_path / "out", "nope/../../../../out.md")
    assert codes(5, outside) == ["reference-escapes-root"]
    assert codes(4, outside) == []
    _, inside = nested(tmp_path / "in", "nope/../../../stakeholders/none.md")
    assert codes(5, inside) == []
    assert codes(4, inside) == ["missing-reference"]


def test_outermost_campaign_is_the_limit(tmp_path):
    outer = campaign(tmp_path / "outer", files={"sites/s.md": "s\n"})
    inner = campaign(outer / "missions/inner")
    inside = mission(inner / "missions/x", "variants: [../../../../sites/s.md]\n")
    assert codes(5, inside) == []


@pytest.mark.parametrize(
    "parent",
    [
        {"manifest.yaml": "name: p\n"},
        {"manifest.yaml": "name: [\n"},
        {},
    ],
    ids=["a-mission", "unreadable", "no-manifest"],
)
def test_missions_directory_of_something_else_is_not_nesting(tmp_path, parent):
    root = build(tmp_path / "p", {**parent, "shared.md": OBJECTIVE})
    inside = mission(root / "missions/x", "variants: [../../shared.md]\n")
    assert codes(5, inside) == ["reference-escapes-root"]


@pytest.mark.parametrize("directory", ["Missions/x", "other/x"])
def test_only_missions_in_lower_case_nests(tmp_path, directory):
    root = campaign(tmp_path, files={"s.md": "s\n"})
    inside = mission(root / directory, "variants: [../../s.md]\n")
    assert codes(5, inside) == ["reference-escapes-root"]


def test_a_campaign_never_uses_upward_paths(tmp_path):
    outer = campaign(tmp_path / "outer")
    inner = campaign(outer / "missions/inner", "variants: [../../campaign.md]\n")
    assert codes(5, inner) == ["reference-escapes-root"]


def test_symbolic_link_that_leaves_the_package(tmp_path):
    (tmp_path / "out.md").write_text("x", encoding="utf-8")
    root = mission(tmp_path / "m", "variants: [variants/v.md]\n", {"variants/": ""})
    try:
        os.symlink(tmp_path / "out.md", root / "variants/v.md")
    except (OSError, NotImplementedError) as error:
        pytest.skip(f"cannot create a symbolic link: {error}")
    assert codes(5, root) == ["reference-escapes-root"]
    assert codes(4, root) == []


@pytest.mark.skipif(sys.platform != "win32", reason="junctions exist on Windows only")
def test_junction_that_leaves_the_package(tmp_path):
    build(tmp_path / "out", {"v.md": "x\n"})
    root = mission(tmp_path / "m", "variants: [variants/v.md]\n")
    command = ["cmd", "/c", "mklink", "/J", str(root / "variants"), str(tmp_path / "out")]
    made = subprocess.run(command, capture_output=True)
    if made.returncode:
        pytest.skip(f"cannot create a junction: exit {made.returncode}")
    assert codes(5, root) == ["reference-escapes-root"]
    assert codes(4, root) == []
