"""Rule 14: `plan.md`, if present, is not empty."""

from __future__ import annotations

import pytest

from packages import PLAN_RULES_APPLY, PLAN_RULES_DO_NOT_APPLY, build, campaign, codes, mission


@pytest.mark.parametrize(
    "content",
    ["x", "# Plan\n", "\ufeffx".encode("utf-8"), b"\xff", b"\x00", "  \n".encode("utf-16")],
)
def test_a_plan_with_content_passes(tmp_path, content):
    assert codes(14, mission(tmp_path, files={"plan.md": content})) == []


@pytest.mark.parametrize("content", ["", " \n\t\r\n", "\ufeff".encode("utf-8"), "\ufeff \n".encode("utf-8")])
def test_an_empty_plan(tmp_path, content):
    assert codes(14, mission(tmp_path, files={"plan.md": content})) == ["empty-plan"]


@pytest.mark.parametrize("files", [{}, {"Plan.md": ""}, {"PLAN.MD": ""}, {"plan.md/": ""}, {"tasks/plan.md": ""}])
def test_no_plan_file_passes(tmp_path, files):
    assert codes(14, mission(tmp_path, files=files)) == []


def test_it_runs_on_a_campaign_too(tmp_path):
    assert codes(14, campaign(tmp_path, files={"plan.md": ""})) == ["empty-plan"]


@pytest.mark.parametrize("version", PLAN_RULES_APPLY)
def test_versions_that_have_the_rule(tmp_path, version):
    assert codes(14, mission(tmp_path, version, {"plan.md": ""})) == ["empty-plan"]


@pytest.mark.parametrize("version", PLAN_RULES_DO_NOT_APPLY)
def test_versions_that_do_not_have_the_rule(tmp_path, version):
    assert codes(14, mission(tmp_path, version, {"plan.md": ""})) == []


@pytest.mark.parametrize("manifest", [None, "name: [\n", "- a\n"])
def test_unreadable_manifest_is_left_to_rule_2(tmp_path, manifest):
    files = {"plan.md": ""} | ({} if manifest is None else {"manifest.yaml": manifest})
    assert codes(14, build(tmp_path, files)) == []


def test_a_plan_that_cannot_be_read_is_not_a_pass(tmp_path, monkeypatch):
    root = mission(tmp_path, files={"plan.md": "x\n"})

    def refuse(path):
        raise PermissionError("denied")

    monkeypatch.setattr(type(root), "read_bytes", refuse)
    assert codes(14, root) == ["empty-plan"]
