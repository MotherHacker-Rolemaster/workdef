"""Rule 12: every task role is a role declared under `roles:`."""

from __future__ import annotations

import pytest

from packages import PLAN_RULES_APPLY, PLAN_RULES_DO_NOT_APPLY, build, campaign, codes, mission, rule

TASK = "tasks:\n  - {path: tasks/a.md, role: analyst}\n"


def test_a_declared_role_passes(tmp_path):
    manifest = TASK + "roles:\n  - {name: writer}\n  - {name: analyst, description: reads}\n"
    assert codes(12, mission(tmp_path, manifest)) == []


def test_tasks_without_a_role_need_no_declaration(tmp_path):
    assert codes(12, mission(tmp_path, "tasks: [tasks/a.md, {path: tasks/b.md}]\n")) == []


@pytest.mark.parametrize(
    "roles",
    [
        "",
        "roles: []\n",
        "roles:\n",
        "roles: analyst\n",
        "roles: {name: analyst}\n",
        "roles: {analyst: x}\n",
        "roles: [analyst]\n",
        "roles: [{role: analyst}]\n",
        "roles: [{name: Analyst}]\n",
        "roles: [{name: 'analyst '}]\n",
        "roles: [{name: [analyst]}]\n",
    ],
)
def test_undeclared_role(tmp_path, roles):
    errors = rule(12)(mission(tmp_path, TASK + roles))
    assert [error.code for error in errors] == ["undeclared-role"]
    assert "'analyst'" in errors[0].message and "'tasks/a.md'" in errors[0].message


def test_entries_of_roles_that_are_not_understood_are_ignored(tmp_path):
    manifest = TASK + "roles: [5, ~, x, [y], {name: 5}, {}, {name: analyst}]\n"
    assert codes(12, mission(tmp_path, manifest)) == []


def test_an_empty_role_is_not_declared(tmp_path):
    assert codes(12, mission(tmp_path, "tasks: [{path: tasks/a.md, role: ''}]\n")) == ["undeclared-role"]


@pytest.mark.parametrize(
    "entry", ["{role: x}", "{path: '', role: x}", "{path: tasks/a.md, role: 5}", "{path: tasks/a.md, role: }"]
)
def test_what_rule_10_rejects_is_ignored(tmp_path, entry):
    assert codes(12, mission(tmp_path, f"tasks:\n  - {entry}\n")) == []


def test_the_role_counts_when_another_key_is_rejected(tmp_path):
    manifest = "tasks:\n  - {path: tasks/a.md, depends_on: x, milestone: 1, role: x}\n"
    assert codes(12, mission(tmp_path, manifest)) == ["undeclared-role"]


def test_a_task_listed_twice_with_the_same_undeclared_role_gives_one_error(tmp_path):
    manifest = "tasks:\n" + "".join(
        f"  - {{path: {path}, role: x}}\n" for path in ("tasks/a.md", "tasks/a.md", "./tasks//a.md")
    )
    assert codes(12, mission(tmp_path, manifest)) == ["undeclared-role"]


def test_each_undeclared_role_of_a_task_is_reported(tmp_path):
    manifest = "tasks:\n  - {path: tasks/a.md, role: x}\n  - {path: tasks/a.md, role: y}\n"
    assert codes(12, mission(tmp_path, manifest)) == ["undeclared-role"] * 2


def test_a_name_from_the_package_is_printed_on_one_line(tmp_path):
    errors = rule(12)(mission(tmp_path, 'tasks: [{path: "a\\nb", role: "r\\nPASS"}]\n'))
    assert [error.code for error in errors] == ["undeclared-role"]
    assert "\n" not in errors[0].message


def test_it_runs_on_a_campaign_too(tmp_path):
    assert codes(12, campaign(tmp_path, TASK)) == ["undeclared-role"]


@pytest.mark.parametrize("version", PLAN_RULES_APPLY)
def test_versions_that_have_the_rule(tmp_path, version):
    assert codes(12, mission(tmp_path, version + TASK)) == ["undeclared-role"]


@pytest.mark.parametrize("version", PLAN_RULES_DO_NOT_APPLY)
def test_versions_that_do_not_have_the_rule(tmp_path, version):
    assert codes(12, mission(tmp_path, version + TASK)) == []


def test_unreadable_manifest_is_left_to_rule_2(tmp_path):
    assert codes(12, build(tmp_path, {"manifest.yaml": "tasks: [\n"})) == []
