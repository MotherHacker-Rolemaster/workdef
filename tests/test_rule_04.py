"""Rule 4: every file referenced from the manifest exists."""

from __future__ import annotations

import pytest

from packages import OBJECTIVE, campaign, codes, mission

FILES = {"tasks/a.md": OBJECTIVE, "tasks/b.md": OBJECTIVE, "bindings/d.yaml": "role: r\n", "variants/v.md": "v\n"}


def test_every_kind_of_reference_passes(tmp_path):
    manifest = (
        "tasks:\n  - tasks/a.md\n  - path: ./tasks/b.md\n"
        "bindings:\n  - bindings/d.yaml\nvariants:\n  - variants//v.md\n"
    )
    assert codes(4, mission(tmp_path / "m", manifest, FILES)) == []
    root = campaign(tmp_path / "c", "missions:\n  - missions/x\n", {"missions/x/": ""})
    assert codes(4, root) == []


@pytest.mark.parametrize(
    "manifest",
    [
        "tasks: [tasks/none.md]\n",
        "tasks:\n  - path: tasks/none.md\n",
        "bindings: [bindings/none.yaml]\n",
        "variants: [variants/none.md]\n",
        "missions: [missions/none]\n",
        "tasks: [tasks]\n",
        "variants: [variants/]\n",
        "missions: [tasks/a.md]\n",
        "tasks: [tasks/a.md/b]\n",
        "tasks: [Tasks/a.md]\n",
        "tasks: [tasks/A.md]\n",
        "tasks: [tasks/a.md.]\n",
        "tasks: ['tasks\\a.md']\n",
        'tasks: ["tasks/a\\0.md"]\n',
        "bindings: ['']\n",
        "bindings: ['  ']\n",
        "variants: [5]\n",
        "variants: [null]\n",
        "missions: [{path: missions/x}]\n",
    ],
)
def test_missing_reference(tmp_path, manifest):
    assert codes(4, mission(tmp_path, manifest, FILES)) == ["missing-reference"]


@pytest.mark.parametrize(
    "manifest",
    [
        "tasks: [5, '', ~, {role: r}, {path: ''}, {path: 3}, [tasks/none.md]]\n",
        "tasks: tasks/none.md\nbindings: {a: b}\nvariants:\nmissions: 3\n",
        "tasks: [../none.md, /none.md]\n",
    ],
)
def test_references_that_other_rules_report_are_left_to_them(tmp_path, manifest):
    assert codes(4, mission(tmp_path, manifest)) == []
