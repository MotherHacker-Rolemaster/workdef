"""Rule 13: every listed task file has an Objective section."""

from __future__ import annotations

import pytest

from packages import OBJECTIVE, PLAN_RULES_APPLY, PLAN_RULES_DO_NOT_APPLY, build, campaign, codes, mission, rule

LIST = "tasks: [tasks/a.md]\n"


@pytest.mark.parametrize(
    "content",
    [OBJECTIVE, "# Objective\n", "## objective ##\n\nx\n", "\ufeff## Objective\n".encode("utf-8")],
)
def test_a_task_with_an_objective_passes(tmp_path, content):
    assert codes(13, mission(tmp_path, LIST, {"tasks/a.md": content})) == []


@pytest.mark.parametrize(
    "content",
    [
        "",
        "  \n\t\n",
        "\ufeff".encode("utf-8"),
        "# Title\n\nDo it.\n",
        "### Objective\n",
        "```\n## Objective\n```\n",
        b"## Objective\n\n\xff\n",
        "## Objective\n".encode("utf-16"),
    ],
)
def test_a_task_without_an_objective(tmp_path, content):
    errors = rule(13)(mission(tmp_path, LIST, {"tasks/a.md": content}))
    assert [error.code for error in errors] == ["missing-task-objective"]
    assert "'tasks/a.md'" in errors[0].message


def test_both_forms_are_read(tmp_path):
    manifest = "tasks:\n  - tasks/a.md\n  - {path: tasks/b.md, depends_on: x, role: 5}\n"
    root = mission(tmp_path, manifest, {"tasks/a.md": "x\n", "tasks/b.md": "x\n"})
    assert codes(13, root) == ["missing-task-objective"] * 2


def test_a_task_listed_twice_gives_one_error(tmp_path):
    manifest = "tasks: [tasks/a.md, ./tasks//a.md, {path: tasks/a.md}]\n"
    assert codes(13, mission(tmp_path, manifest, {"tasks/a.md": "x\n"})) == ["missing-task-objective"]


@pytest.mark.parametrize(
    "reference",
    [
        "tasks/none.md",
        "Tasks/a.md",
        "tasks/A.md",
        "tasks",
        "tasks\\a.md",
        "../out.md",
        "tasks/../tasks/a.md",
        "/tasks/a.md",
        "C:/tasks/a.md",
    ],
)
def test_a_reference_that_rule_4_or_5_reports_is_not_read(tmp_path, reference):
    build(tmp_path, {"out.md": "x\n"})
    root = mission(tmp_path / "m", f"tasks: ['{reference}']\n", {"tasks/a.md": "x\n"})
    assert codes(4, root) + codes(5, root) != []
    assert codes(13, root) == []


def test_a_nested_mission_may_take_a_task_from_its_campaign(tmp_path):
    root = campaign(tmp_path, files={"shared.md": "x\n"})
    nested = mission(root / "missions/a", "tasks: [../../shared.md]\n")
    assert codes(13, nested) == ["missing-task-objective"]


@pytest.mark.parametrize("entry", ["5", "{role: r}", "{path: ''}", "{path: [tasks/a.md]}"])
def test_what_rule_10_rejects_is_ignored(tmp_path, entry):
    assert codes(13, mission(tmp_path, f"tasks:\n  - {entry}\n", {"tasks/a.md": "x\n"})) == []


def test_it_runs_on_a_campaign_too(tmp_path):
    assert codes(13, campaign(tmp_path, LIST, {"tasks/a.md": "x\n"})) == ["missing-task-objective"]


@pytest.mark.parametrize("version", PLAN_RULES_APPLY)
def test_versions_that_have_the_rule(tmp_path, version):
    assert codes(13, mission(tmp_path, version + LIST, {"tasks/a.md": "x\n"})) == ["missing-task-objective"]


@pytest.mark.parametrize("version", PLAN_RULES_DO_NOT_APPLY)
def test_versions_that_do_not_have_the_rule(tmp_path, version):
    assert codes(13, mission(tmp_path, version + LIST, {"tasks/a.md": "x\n"})) == []


def test_unreadable_manifest_is_left_to_rule_2(tmp_path):
    root = build(tmp_path, {"manifest.yaml": "tasks: [\n", "tasks/a.md": "x\n"})
    assert codes(13, root) == []
