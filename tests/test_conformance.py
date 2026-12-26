"""Driver of the conformance corpus in `conformance/`.

Every valid case must pass the command; every invalid case must fail with the code that
`conformance/manifest.json` gives it. The index must agree with the case directories and cover
every rule and every error code of `rules.RULES`.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from workdef import rules
from workdef.cli import main

CORPUS = Path(__file__).resolve().parents[1] / "conformance"
KINDS = ("valid", "invalid")


def read_index(corpus: Path) -> list[dict]:
    return json.loads((corpus / "manifest.json").read_text(encoding="utf-8"))


def problems(corpus: Path) -> list[str]:
    """What is wrong with the index of a corpus: an empty list when nothing is."""
    index = read_index(corpus)
    if not index:
        return ["the index is empty"]
    listed = {f"{case['kind']}/{case['slug']}" for case in index}
    found = {f"{kind}/{path.name}" for kind in KINDS for path in (corpus / kind).iterdir() if path.is_dir()}
    wrong = [f"{name} is in the index and has no directory" for name in sorted(listed - found)]
    wrong += [f"{name} is a directory and is not in the index" for name in sorted(found - listed)]

    declared = {entry.number: entry.codes for entry in rules.RULES}
    invalid = [case for case in index if case["kind"] == "invalid"]
    wrong += [
        f"invalid/{case['slug']}: rule {case['rule']} does not declare the code {case['code']}"
        for case in invalid
        if case["code"] not in declared.get(case["rule"], ())
    ]
    with_case = {case["rule"] for case in invalid}
    wrong += [f"rule {number} has no invalid case" for number in declared if number not in with_case]
    with_case = {case["code"] for case in invalid}
    codes = [code for entry in declared.values() for code in entry]
    wrong += [f"code {code} has no invalid case" for code in codes if code not in with_case]
    return wrong


INDEX = read_index(CORPUS)
VALID = [case for case in INDEX if case["kind"] == "valid"]
INVALID = [case for case in INDEX if case["kind"] == "invalid"]


@pytest.mark.parametrize("case", VALID, ids=[case["slug"] for case in VALID])
def test_valid_case_passes(case, capsys):
    path = CORPUS / "valid" / case["slug"]
    status = main(["validate", str(path)])
    out = capsys.readouterr().out
    assert status == 0, out
    assert out == f"{path}: PASS\n"


@pytest.mark.parametrize("case", INVALID, ids=[case["slug"] for case in INVALID])
def test_invalid_case_fails_with_its_code(case, capsys):
    status = main(["validate", str(CORPUS / "invalid" / case["slug"])])
    out = capsys.readouterr().out
    assert status == 1, out
    assert f"\n  {case['code']}: " in out, f"rule {case['rule']} expects {case['code']}:\n{out}"


def test_the_index_agrees_with_the_corpus_and_the_rules():
    assert problems(CORPUS) == []


# The checks of `problems`, each on a broken copy of the corpus.


@pytest.fixture
def copy(tmp_path):
    return Path(shutil.copytree(CORPUS, tmp_path / "conformance"))


def write_index(corpus: Path, index: list[dict]) -> None:
    (corpus / "manifest.json").write_text(json.dumps(index), encoding="utf-8")


def drop(corpus: Path, code: str) -> None:
    """Remove the cases of a code, from the index and from disk."""
    index = read_index(corpus)
    for case in index:
        if case["code"] == code:
            shutil.rmtree(corpus / case["kind"] / case["slug"])
    write_index(corpus, [case for case in index if case["code"] != code])


def test_an_empty_index_is_a_problem(copy):
    write_index(copy, [])
    assert problems(copy) == ["the index is empty"]


def test_a_case_without_a_directory_is_a_problem(copy):
    shutil.rmtree(copy / "valid" / "minimal")
    assert problems(copy) == ["valid/minimal is in the index and has no directory"]


@pytest.mark.parametrize("kind", KINDS)
def test_a_directory_that_is_not_in_the_index_is_a_problem(copy, kind):
    (copy / kind / "stray").mkdir()
    assert problems(copy) == [f"{kind}/stray is a directory and is not in the index"]


def test_a_rule_without_a_case_is_a_problem(copy):
    drop(copy, "empty-plan")
    assert problems(copy) == ["rule 14 has no invalid case", "code empty-plan has no invalid case"]


def test_a_code_without_a_case_is_a_problem(copy):
    drop(copy, "dependency-cycle")  # rule 11 keeps the case of its other code
    assert problems(copy) == ["code dependency-cycle has no invalid case"]


def test_a_code_under_the_wrong_rule_is_a_problem(copy):
    index = read_index(copy)
    case = next(case for case in index if case["code"] == "dependency-cycle")
    case["rule"] = 12
    write_index(copy, index)
    assert problems(copy) == [f"invalid/{case['slug']}: rule 12 does not declare the code dependency-cycle"]
