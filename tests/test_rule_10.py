"""Rule 10: the shape of each entry of `tasks:`."""

from __future__ import annotations

import pytest

from packages import PLAN_RULES_APPLY, PLAN_RULES_DO_NOT_APPLY, build, campaign, codes, mission, rule


def test_both_forms_with_every_key_pass(tmp_path):
    manifest = (
        "tasks:\n"
        "  - tasks/a.md\n"
        "  - path: tasks/b.md\n"
        "  - {path: tasks/c.md, depends_on: [], role: r, milestone: false, unknown: 5}\n"
        "  - {path: tasks/d.md, depends_on: [tasks/a.md], role: '', milestone: true}\n"
    )
    assert codes(10, mission(tmp_path, manifest)) == []


@pytest.mark.parametrize(
    "entry",
    [
        "''",
        "'  '",
        "~",
        "5",
        "true",
        "[tasks/a.md]",
        "{}",
        "{role: r}",
        "{path: ''}",
        "{path: '  '}",
        "{path: }",
        "{path: 3}",
        "{path: [tasks/a.md]}",
        "{path: tasks/a.md, depends_on: tasks/b.md}",
        "{path: tasks/a.md, depends_on: }",
        "{path: tasks/a.md, depends_on: {a: b}}",
        "{path: tasks/a.md, depends_on: [tasks/b.md, 5]}",
        "{path: tasks/a.md, depends_on: [~]}",
        "{path: tasks/a.md, role: }",
        "{path: tasks/a.md, role: [r]}",
        "{path: tasks/a.md, role: 5}",
        "{path: tasks/a.md, milestone: }",
        "{path: tasks/a.md, milestone: 1}",
        "{path: tasks/a.md, milestone: 'true'}",
    ],
)
def test_invalid_entry(tmp_path, entry):
    assert codes(10, mission(tmp_path, f"tasks:\n  - {entry}\n")) == ["invalid-task-entry"]


def test_each_defect_of_each_entry_is_reported_with_its_position(tmp_path):
    manifest = "tasks:\n  - tasks/a.md\n  - 5\n  - {path: tasks/b.md, role: 5, milestone: 1}\n"
    errors = rule(10)(mission(tmp_path, manifest))
    assert [error.code for error in errors] == ["invalid-task-entry"] * 3
    assert [error.message.split(":")[0] for error in errors] == ["tasks entry 2", "tasks entry 3", "tasks entry 3"]


@pytest.mark.parametrize("manifest", ["", "tasks: []\n", "tasks: tasks/a.md\n", "tasks: {a: b}\n", "tasks:\n"])
def test_no_list_of_tasks_is_not_for_rule_10(tmp_path, manifest):
    assert codes(10, mission(tmp_path, manifest)) == []


def test_it_runs_on_a_campaign_too(tmp_path):
    assert codes(10, campaign(tmp_path, "tasks: [5]\n")) == ["invalid-task-entry"]


@pytest.mark.parametrize("version", PLAN_RULES_APPLY)
def test_versions_that_have_the_rule(tmp_path, version):
    assert codes(10, mission(tmp_path, f"{version}tasks: [5]\n")) == ["invalid-task-entry"]


@pytest.mark.parametrize("version", PLAN_RULES_DO_NOT_APPLY)
def test_versions_that_do_not_have_the_rule(tmp_path, version):
    assert codes(10, mission(tmp_path, f"{version}tasks: [5]\n")) == []


def test_unreadable_manifest_is_left_to_rule_2(tmp_path):
    assert codes(10, build(tmp_path, {"manifest.yaml": "tasks: [5\n"})) == []
