"""Rule 3: `kind`, if present, is `mission` or `campaign`."""

from __future__ import annotations

import pytest

from packages import campaign, codes, mission


@pytest.mark.parametrize("manifest", ["", "kind: mission\n"])
def test_known_kind_passes(tmp_path, manifest):
    assert codes(3, mission(tmp_path, manifest)) == []
    assert codes(3, campaign(tmp_path / "c")) == []


@pytest.mark.parametrize("value", ["", "task", "Mission", "[mission]", "5", "{a: b}"])
def test_invalid_kind(tmp_path, value):
    assert codes(3, mission(tmp_path, f"kind: {value}\n")) == ["invalid-kind"]


def test_skipped_when_the_manifest_cannot_be_read(tmp_path):
    assert codes(3, mission(tmp_path, "kind: [\n")) == []
