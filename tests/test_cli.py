"""Tests for the `workdef` command-line interface."""

from __future__ import annotations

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
