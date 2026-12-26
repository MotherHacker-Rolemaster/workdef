"""Rule 7: `spec_version`, if present, is a known version."""

from __future__ import annotations

import pytest

from packages import codes, mission


@pytest.mark.parametrize(
    "manifest",
    ["", 'spec_version: "0.1"\n', 'spec_version: "0.2"\n', 'spec_version: "0.3"\n', "spec_version: 0.3\n"],
)
def test_known_version_passes(tmp_path, manifest):
    assert codes(7, mission(tmp_path, manifest)) == []


@pytest.mark.parametrize(
    "value",
    ["", "'0.4'", "0.4", "3", "'0.3.0'", "[0.3]", "{a: b}", "2026-01-01", "0x" + "f" * 5000],
    ids=["null", "string", "float", "int", "patch", "list", "mapping", "date", "huge-int"],
)
def test_unsupported_version(tmp_path, value):
    assert codes(7, mission(tmp_path, f"spec_version: {value}\n")) == ["unsupported-spec-version"]
