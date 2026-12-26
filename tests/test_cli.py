"""Tests for the `workdef` command-line interface."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from workdef import rules
from workdef.cli import main


def test_help_exits_zero_and_lists_validate(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--help"])
    assert exit_info.value.code == 0
    assert "validate" in capsys.readouterr().out


def test_no_command_is_a_usage_error():
    with pytest.raises(SystemExit) as exit_info:
        main([])
    assert exit_info.value.code == 2


def test_empty_rule_set_exits_zero_and_says_nothing_was_checked(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(rules, "RULES", ())
    assert main(["validate", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "no rule is implemented" in out
    assert "PASS" not in out.replace("not a PASS", "")


@pytest.mark.parametrize("name", ["missing", "file.md"])
def test_path_that_is_not_a_directory_is_a_usage_error(tmp_path, capsys, name):
    (tmp_path / "file.md").write_text("x", encoding="utf-8")
    assert main(["validate", str(tmp_path / name)]) == 2
    assert "not a directory" in capsys.readouterr().err


def test_error_from_a_rule_fails_with_its_code(tmp_path, capsys, monkeypatch):
    def failing_rule(root):
        return [rules.Error("some-code", "something is wrong")]

    monkeypatch.setattr(rules, "RULES", (rules.Registered(3, ("some-code",), failing_rule),))
    assert main(["validate", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "FAIL" in out
    assert "some-code: something is wrong" in out


def fake_rules(numbers):
    return tuple(rules.Registered(number, (), lambda root: []) for number in numbers)


def test_the_whole_rule_set_without_errors_is_a_pass(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(rules, "RULES", fake_rules(range(1, 15)))
    assert main(["validate", str(tmp_path)]) == 0
    assert capsys.readouterr().out == f"{tmp_path}: PASS\n"


@pytest.mark.parametrize(
    "numbers, checked, missing",
    [
        ((1,), "1", "2-14"),
        (range(1, 10), "1-9", "10-14"),
        ((1, 2, 3, 5, *range(7, 15)), "1-3, 5, 7-14", "4, 6"),
    ],
)
def test_a_partial_rule_set_is_never_a_pass(tmp_path, capsys, monkeypatch, numbers, checked, missing):
    monkeypatch.setattr(rules, "RULES", fake_rules(numbers))
    assert main(["validate", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert out == f"{tmp_path}: no errors in rules {checked}; rules not checked: {missing} (not a PASS)\n"


# capsys does not encode, so these run the command in a process of its own.
@pytest.mark.parametrize(
    "encoding, manifest, code",
    [
        ("cp1252", 'missions: ["missions/\\u65e5"]\nkind: campaign\n', "invalid-mission"),
        ("cp1252", 'variants: ["variants/a\\u2192b.md"]\n', "missing-reference"),
        ("cp1252", "kind: \u4efb\u52a1\n", "invalid-kind"),
        ("cp1252", "x: \u65e5: \u672c: [\n", "invalid-yaml"),
        ("utf-8", 'missions: ["missions/\\ud800"]\nkind: campaign\n', "invalid-mission"),
        ("utf-8", 'variants: ["variants/\\ud800"]\n', "missing-reference"),
    ],
)
def test_content_that_the_output_cannot_encode_still_ends_in_a_code(tmp_path, encoding, manifest, code):
    (tmp_path / "manifest.yaml").write_text(f"name: m\n{manifest}", encoding="utf-8")
    for name in ("mission.md", "campaign.md"):
        (tmp_path / name).write_text("## Objective\n", encoding="utf-8")
    source = Path(__file__).resolve().parents[1] / "pysrc"
    env = {**os.environ, "PYTHONPATH": str(source), "PYTHONIOENCODING": f"{encoding}:strict"}
    run = subprocess.run(
        [sys.executable, "-m", "workdef.cli", "validate", str(tmp_path)], capture_output=True, env=env
    )
    out, err = run.stdout.decode(encoding), run.stderr.decode(encoding, "replace")
    assert err == ""
    assert run.returncode == 1
    assert f"  {code}: " in out


def test_a_failure_of_a_partial_rule_set_says_which_rules_were_checked(tmp_path, capsys, monkeypatch):
    failing = rules.Registered(1, ("some-code",), lambda root: [rules.Error("some-code", "wrong")])
    monkeypatch.setattr(rules, "RULES", (failing, *fake_rules(range(2, 10))))
    assert main(["validate", str(tmp_path)]) == 1
    header = capsys.readouterr().out.splitlines()[0]
    assert header == f"{tmp_path}: FAIL (rules checked: 1-9; rules not checked: 10-14)"


def test_a_failure_of_the_whole_rule_set_is_a_plain_fail(tmp_path, capsys, monkeypatch):
    failing = rules.Registered(1, ("some-code",), lambda root: [rules.Error("some-code", "wrong")])
    monkeypatch.setattr(rules, "RULES", (failing, *fake_rules(range(2, 15))))
    assert main(["validate", str(tmp_path)]) == 1
    assert capsys.readouterr().out.splitlines()[0] == f"{tmp_path}: FAIL"
