"""Rule 11: dependencies are listed tasks, and they form no cycle."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from packages import PLAN_RULES_APPLY, PLAN_RULES_DO_NOT_APPLY, build, campaign, codes, mission, rule


def tasks(graph: dict[str, list[str]]) -> str:
    """The `tasks:` list of a manifest, in the object form."""
    entries = ""
    for path, deps in graph.items():
        listed = ", ".join(f"'{dep}'" for dep in deps)  # apart: Python 3.10 does not nest these quotes
        entries += f"  - {{path: '{path}', depends_on: [{listed}]}}\n"
    return f"tasks:\n{entries}"


def test_a_diamond_passes(tmp_path):
    graph = {"tasks/d.md": ["tasks/b.md", "tasks/c.md"], "tasks/b.md": ["tasks/a.md"],
             "tasks/c.md": ["tasks/a.md"], "tasks/a.md": []}
    assert codes(11, mission(tmp_path, tasks(graph))) == []


def test_a_dependency_on_a_task_in_the_short_form_passes(tmp_path):
    manifest = "tasks:\n  - tasks/a.md\n  - {path: tasks/b.md, depends_on: [tasks/a.md]}\n"
    assert codes(11, mission(tmp_path, manifest)) == []


def test_a_self_loop_is_a_cycle(tmp_path):
    errors = rule(11)(mission(tmp_path, tasks({"tasks/a.md": ["tasks/a.md"]})))
    assert [error.code for error in errors] == ["dependency-cycle"]
    assert "'tasks/a.md' -> 'tasks/a.md'" in errors[0].message


def test_a_cycle_of_three_tasks_is_written_out_the_same_on_every_run(tmp_path):
    graph = {"tasks/0.md": ["tasks/a.md"], "tasks/a.md": ["tasks/b.md"], "tasks/b.md": ["tasks/c.md"],
             "tasks/c.md": ["tasks/a.md"]}
    root = mission(tmp_path, tasks(graph))
    errors = rule(11)(root)
    assert [error.code for error in errors] == ["dependency-cycle"]
    assert errors[0].message.endswith("'tasks/a.md' -> 'tasks/b.md' -> 'tasks/c.md' -> 'tasks/a.md'")
    assert "tasks/0.md" not in errors[0].message
    assert rule(11)(root)[0].message == errors[0].message


def test_the_cycle_that_is_written_out_does_not_depend_on_the_hash_seed(tmp_path):
    # A task that leads to eight cycles: the search may take only the order of the lists.
    loops = [f"tasks/{n}.md" for n in range(8)]
    root = mission(tmp_path, tasks({"tasks/root.md": loops, **{path: [path] for path in loops}}))
    source = Path(__file__).resolve().parents[1] / "pysrc"
    found = []
    for seed in range(6):
        env = {**os.environ, "PYTHONPATH": str(source), "PYTHONHASHSEED": str(seed)}
        command = [sys.executable, "-m", "workdef.cli", "validate", str(root)]
        out = subprocess.run(command, capture_output=True, text=True, env=env).stdout
        found.append([line for line in out.splitlines() if "dependency-cycle" in line])
    expected = "  dependency-cycle: tasks: each depends on the next one: 'tasks/0.md' -> 'tasks/0.md'"
    assert found == [[expected]] * 6


@pytest.mark.parametrize("dependency", ["tasks/none.md", "Tasks/a.md", "tasks/A.md", "tasks\\a.md", "", "  "])
def test_a_dependency_that_is_not_listed(tmp_path, dependency):
    graph = {"tasks/a.md": [], "tasks/b.md": [dependency]}
    errors = rule(11)(mission(tmp_path, tasks(graph)))
    assert [error.code for error in errors] == ["unknown-dependency"]
    assert repr(dependency) in errors[0].message


def test_a_path_named_dot_is_not_the_empty_dependency(tmp_path):
    assert codes(11, mission(tmp_path, tasks({".": [""]}))) == ["unknown-dependency"]


def test_paths_are_compared_after_normalising(tmp_path):
    graph = {"./tasks/a.md": [], "tasks//b.md": ["tasks/./a.md", "tasks/x/../a.md"]}
    assert codes(11, mission(tmp_path / "ok", tasks(graph))) == []
    cycle = {"./tasks/a.md": ["tasks/b.md"], "tasks/b.md": ["tasks//a.md"]}
    assert codes(11, mission(tmp_path / "cycle", tasks(cycle))) == ["dependency-cycle"]


@pytest.mark.parametrize("first", [True, False])
def test_a_path_listed_twice_adds_up_its_dependencies(tmp_path, first):
    entries = ["  - {path: tasks/a.md, depends_on: [tasks/b.md]}\n", "  - ./tasks/a.md\n"]
    if not first:
        entries.reverse()
    manifest = "tasks:\n" + "".join(entries) + "  - {path: tasks/b.md, depends_on: [tasks/a.md]}\n"
    assert codes(11, mission(tmp_path, manifest)) == ["dependency-cycle"]


def test_the_same_unknown_dependency_of_a_task_is_reported_once(tmp_path):
    manifest = "tasks:\n" + "  - {path: tasks/a.md, depends_on: [tasks/x.md, ./tasks/x.md]}\n" * 2
    assert codes(11, mission(tmp_path, manifest)) == ["unknown-dependency"]


def test_an_unknown_dependency_and_a_cycle_are_both_reported(tmp_path):
    graph = {"tasks/a.md": ["tasks/x.md", "tasks/a.md"]}
    assert codes(11, mission(tmp_path, tasks(graph))) == ["unknown-dependency", "dependency-cycle"]


@pytest.mark.parametrize(
    "entry",
    [
        "5",
        "{depends_on: [tasks/x.md]}",
        "{path: '', depends_on: [tasks/x.md]}",
        "{path: 3, depends_on: [tasks/x.md]}",
        "{path: tasks/a.md, depends_on: tasks/x.md}",
        "{path: tasks/a.md, depends_on: [tasks/x.md, 5]}",
    ],
)
def test_what_rule_10_rejects_is_ignored(tmp_path, entry):
    assert codes(11, mission(tmp_path, f"tasks:\n  - {entry}\n")) == []


def test_dependencies_count_when_another_key_is_rejected(tmp_path):
    manifest = "tasks:\n  - {path: tasks/a.md, role: 5, milestone: 1, depends_on: [tasks/x.md]}\n"
    assert codes(11, mission(tmp_path, manifest)) == ["unknown-dependency"]


def chain(length: int, closed: bool) -> str:
    graph = {f"tasks/{n}.md": [f"tasks/{n + 1}.md"] for n in range(length - 1)}
    graph[f"tasks/{length - 1}.md"] = ["tasks/0.md"] if closed else []
    return tasks(graph)


def test_a_chain_of_2000_tasks_passes(tmp_path):
    assert codes(11, mission(tmp_path, chain(2000, closed=False))) == []


def test_a_cycle_of_2000_tasks_is_found(tmp_path):
    assert codes(11, mission(tmp_path, chain(2000, closed=True))) == ["dependency-cycle"]


def test_a_name_from_the_package_is_printed_on_one_line(tmp_path):
    manifest = 'tasks:\n  - {path: "a\\nPASS", depends_on: ["a\\nPASS", "b\\x1b"]}\n'
    for error in rule(11)(mission(tmp_path, manifest)):
        assert "\n" not in error.message and "\x1b" not in error.message


def test_rule_8_applies_it_to_a_listed_mission(tmp_path):
    root = campaign(tmp_path, "missions: [missions/a]\n")
    mission(root / "missions/a", tasks({"tasks/a.md": ["tasks/a.md"]}), {"tasks/a.md": "## Objective\n"})
    errors = [error for number in range(1, 15) for error in rule(number)(root)]
    assert [(error.code, error.rule) for error in errors] == [("invalid-mission", 8), ("dependency-cycle", 11)]


@pytest.mark.parametrize(
    "campaign_version, mission_version, expected",
    [('"0.2"', '"0.3"', ["invalid-mission", "dependency-cycle"]), ('"0.3"', '"0.2"', [])],
)
def test_a_listed_mission_has_its_own_version(tmp_path, campaign_version, mission_version, expected):
    root = campaign(tmp_path, f"spec_version: {campaign_version}\nmissions: [missions/a]\n")
    manifest = f"spec_version: {mission_version}\n" + tasks({"tasks/a.md": ["tasks/a.md"]})
    mission(root / "missions/a", manifest, {"tasks/a.md": "## Objective\n"})
    assert codes(8, root) == expected


@pytest.mark.parametrize("version", PLAN_RULES_APPLY)
def test_versions_that_have_the_rule(tmp_path, version):
    root = mission(tmp_path, version + tasks({"tasks/a.md": ["tasks/a.md"]}))
    assert codes(11, root) == ["dependency-cycle"]


@pytest.mark.parametrize("version", PLAN_RULES_DO_NOT_APPLY)
def test_versions_that_do_not_have_the_rule(tmp_path, version):
    assert codes(11, mission(tmp_path, version + tasks({"tasks/a.md": ["tasks/a.md", "x"]}))) == []


def test_unreadable_manifest_is_left_to_rule_2(tmp_path):
    assert codes(11, build(tmp_path, {"manifest.yaml": "tasks: [\n"})) == []
