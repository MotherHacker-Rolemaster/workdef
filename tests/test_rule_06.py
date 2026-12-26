"""Rule 6: manifest fields have the declared types."""

from __future__ import annotations

import pytest

from packages import codes, mission

LISTS = ["tasks", "roles", "bindings", "variants", "missions", "inputs", "outputs"]


def test_declared_types_and_unknown_keys_pass(tmp_path):
    manifest = "description: d\nextra: 3\n" + "".join(f"{field}: []\n" for field in LISTS)
    assert codes(6, mission(tmp_path, manifest)) == []


@pytest.mark.parametrize("field", LISTS)
@pytest.mark.parametrize("value", ["", "text", "{a: b}", "3"])
def test_field_that_is_not_a_list(tmp_path, field, value):
    assert codes(6, mission(tmp_path, f"{field}: {value}\n")) == ["schema-violation"]


@pytest.mark.parametrize(
    "manifest", ["name:\n", "name: 5\n", "name: n\ndescription:\n", "name: n\ndescription: [d]\n"]
)
def test_name_or_description_that_is_not_a_string(tmp_path, manifest):
    assert codes(6, mission(tmp_path, files={"manifest.yaml": manifest})) == ["schema-violation"]


def test_one_error_per_field(tmp_path):
    assert codes(6, mission(tmp_path, "tasks: a\nroles: b\n")) == ["schema-violation"] * 2
