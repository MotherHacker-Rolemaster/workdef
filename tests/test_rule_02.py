"""Rule 2: manifest.yaml exists, parses as YAML, is a mapping and has a non-empty name."""

from __future__ import annotations

import pytest

from packages import OBJECTIVE, build, codes, mission
from workdef.cli import main


def test_mapping_with_name_passes(tmp_path):
    assert codes(2, mission(tmp_path)) == []


def test_bom_is_accepted(tmp_path):
    assert codes(2, mission(tmp_path, files={"manifest.yaml": b"\xef\xbb\xbfname: m\n"})) == []


def test_missing_manifest(tmp_path):
    assert codes(2, build(tmp_path, {"mission.md": OBJECTIVE})) == ["missing-manifest"]


def test_manifest_name_is_case_sensitive(tmp_path):
    root = build(tmp_path, {"Manifest.yaml": "name: m\n", "mission.md": OBJECTIVE})
    assert codes(2, root) == ["missing-manifest"]


def test_manifest_that_is_a_directory(tmp_path):
    assert codes(2, build(tmp_path, {"manifest.yaml/": ""})) == ["missing-manifest"]


UNREADABLE = {
    "syntax": "name: [\n",
    "list": "- name: m\n",
    "scalar": "m\n",
    "empty": "",
    "two-documents": "name: m\n---\nname: n\n",
    "not-utf8": b"name: \xff\n",
    "impossible-date": "name: m\nwhen: 2026-13-45\n",
    "bad-bool": "name: m\nflag: !!bool maybe\n",
    "too-deep": "name: " + "[" * 5000 + "]" * 5000 + "\n",
    "python-tag": "name: !!python/name:os.system\n",
}


@pytest.mark.parametrize("manifest", UNREADABLE.values(), ids=UNREADABLE.keys())
def test_unreadable_manifest_is_invalid_yaml_and_nothing_else(tmp_path, capsys, manifest):
    root = mission(tmp_path, files={"manifest.yaml": manifest})
    assert codes(2, root) == ["invalid-yaml"]
    assert main(["validate", str(root)]) == 1
    captured = capsys.readouterr()
    assert [line.split(":")[0].strip() for line in captured.out.splitlines()[1:]] == ["invalid-yaml"]
    assert captured.err == ""


@pytest.mark.parametrize(
    "manifest",
    ["description: d\n", "name:\n", "name: ''\n", "name: '  '\n", "name: 5\n", "name: [m]\n"],
)
def test_missing_name(tmp_path, manifest):
    assert codes(2, mission(tmp_path, files={"manifest.yaml": manifest})) == ["missing-name"]
