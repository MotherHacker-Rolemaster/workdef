"""Tests for `workdef check-bindings` (decision 0012 of the umbrella repository).

Every test builds its own agents, map and packages under `tmp_path`.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from packages import build, campaign, mission

from workdef import bindings, rules
from workdef.cli import main

SOURCE = Path(__file__).resolve().parents[1] / "pysrc"

try:
    import agentdef.validation.validate  # noqa: F401
except (ImportError, SystemExit):
    HAS_AGENTDEF = False
else:
    HAS_AGENTDEF = True

needs_agentdef = pytest.mark.skipif(
    not HAS_AGENTDEF, reason="agentdef is not installed (pip install -e on a clone of agentdef)"
)

BINDING = "role: analyst\nagent: agentdef:news\n"
MANIFEST = "bindings: [bindings/default.yaml]\n"


def agent(directory: Path, name: str = "news", **files: str | bytes) -> Path:
    """A valid AgentDef package. `files` replaces or adds files; a `_` in a key is a `.`."""
    content = {
        "manifest.yaml": f"name: {name}\ninstructions: [instructions/core.md]\n",
        "agent.md": "# Agent\n\n## Role\n\nReads news.\n",
        "instructions/core.md": "Read.\n",
    }
    content.update({key.replace("_", "."): value for key, value in files.items()})
    return build(directory, content)


def map_file(tmp_path: Path, text: str | bytes = "agentdef:\n  news: agents/news\n") -> Path:
    path = tmp_path / "bindings-map.yaml"
    path.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
    return path


def bound(tmp_path: Path, binding: str | bytes = BINDING, manifest: str = MANIFEST) -> Path:
    return mission(tmp_path / "pkg", manifest, {"bindings/default.yaml": binding})


def run(capsys, package: Path, mapping: Path) -> tuple[int, str, str]:
    status = main(["check-bindings", str(package), "--map", str(mapping)])
    out, err = capsys.readouterr()
    return status, out, err


def line(out: str) -> list[str]:
    lines = out.splitlines()
    assert len(lines) == 1, out
    return lines[0].split(" | ")


# --- Resolved and not checked ---------------------------------------------------------------


@needs_agentdef
def test_a_resolved_binding_is_one_line_and_exit_zero(tmp_path, capsys):
    directory = agent(tmp_path / "agents" / "news")
    status, out, err = run(capsys, bound(tmp_path), map_file(tmp_path))
    assert (status, err) == (0, "")
    assert line(out) == ["m", "analyst", "agentdef:news", os.path.realpath(directory), "valid"]


@needs_agentdef
def test_the_map_is_relative_to_its_own_directory_and_may_go_up(tmp_path, capsys, monkeypatch):
    directory = agent(tmp_path / "agents" / "other-directory")
    mapping = build(tmp_path / "maps", {"map.yaml": "agentdef:\n  news: ../agents/other-directory\n"})
    package = bound(tmp_path)
    monkeypatch.chdir(tmp_path / "pkg")
    status, out, _ = run(capsys, package, mapping / "map.yaml")
    assert status == 0
    assert line(out)[3] == os.path.realpath(directory)


@needs_agentdef
def test_the_source_of_a_binding_is_not_used(tmp_path, capsys):
    agent(tmp_path / "pkg" / "local")
    package = bound(tmp_path, BINDING + "source: local\n")
    status, out, _ = run(capsys, package, map_file(tmp_path, "agentdef: {}\n"))
    assert status == 1
    assert line(out)[3:] == ["-", "binding-not-in-map"]


@needs_agentdef
def test_a_binding_without_role_shows_a_dash(tmp_path, capsys):
    agent(tmp_path / "agents" / "news")
    status, out, _ = run(capsys, bound(tmp_path, "agent: agentdef:news\n"), map_file(tmp_path))
    assert status == 0
    assert line(out)[1] == "-"


@needs_agentdef
@pytest.mark.parametrize("scheme", ["human", "service", "crew"])
def test_other_schemes_are_listed_as_not_checked_and_do_not_fail(tmp_path, capsys, scheme):
    agent(tmp_path / "agents" / "news")
    package = mission(
        tmp_path / "pkg",
        "bindings: [bindings/a.yaml, bindings/b.yaml]\n",
        {"bindings/a.yaml": f"role: boss\nagent: {scheme}:ann\n", "bindings/b.yaml": BINDING},
    )
    status, out, _ = run(capsys, package, map_file(tmp_path))
    assert status == 0
    first, second = out.splitlines()
    assert first == f"m | boss | {scheme}:ann | - | not checked"
    assert second.endswith(" | valid")


@needs_agentdef
def test_a_binding_listed_twice_is_one_line(tmp_path, capsys):
    agent(tmp_path / "agents" / "news")
    package = bound(tmp_path, manifest="bindings: [bindings/default.yaml, ./bindings/default.yaml]\n")
    status, out, _ = run(capsys, package, map_file(tmp_path))
    assert status == 0
    line(out)


# --- One failing test per code --------------------------------------------------------------


def test_the_codes_of_the_command_are_not_codes_of_the_specification():
    assert bindings.CODES == (
        "binding-not-in-map",
        "binding-path-missing",
        "binding-name-mismatch",
        "binding-agent-invalid",
        "binding-malformed",
        "no-agentdef-binding",
    )
    assert not set(bindings.CODES) & {code for entry in rules.RULES for code in entry.codes}


@needs_agentdef
def test_binding_not_in_map(tmp_path, capsys):
    agent(tmp_path / "agents" / "news")
    status, out, _ = run(capsys, bound(tmp_path), map_file(tmp_path, "agentdef:\n  other: agents/news\n"))
    assert status == 1
    assert line(out) == ["m", "analyst", "agentdef:news", "-", "binding-not-in-map"]


@needs_agentdef
@pytest.mark.parametrize("value", ["agents/absent", "agents/News", "Agents/news", "agents/news/agent.md"])
def test_binding_path_missing(tmp_path, capsys, value):
    agent(tmp_path / "agents" / "news")
    status, out, _ = run(capsys, bound(tmp_path), map_file(tmp_path, f"agentdef:\n  news: {value}\n"))
    assert status == 1
    expected = os.path.join(os.path.realpath(tmp_path), *value.split("/"))
    assert line(out)[3:] == [expected, "binding-path-missing"]


@needs_agentdef
def test_binding_name_mismatch(tmp_path, capsys):
    agent(tmp_path / "agents" / "news", name="weather")
    status, out, _ = run(capsys, bound(tmp_path), map_file(tmp_path))
    assert status == 1
    assert line(out)[4] == "binding-name-mismatch (the manifest says 'weather')"


@needs_agentdef
def test_binding_agent_invalid_shows_the_codes_of_agentdef(tmp_path, capsys):
    agent(tmp_path / "agents" / "news", agent_md="# Agent\n")
    status, out, _ = run(capsys, bound(tmp_path), map_file(tmp_path))
    assert status == 1
    assert line(out)[4] == "binding-agent-invalid (missing-role)"


@needs_agentdef
def test_a_mismatch_and_an_invalid_agent_are_both_reported(tmp_path, capsys):
    agent(tmp_path / "agents" / "news", name="weather", agent_md="# Agent\n")
    status, out, _ = run(capsys, bound(tmp_path), map_file(tmp_path))
    assert status == 1
    assert line(out)[4] == (
        "binding-name-mismatch (the manifest says 'weather'), binding-agent-invalid (missing-role)"
    )


@needs_agentdef
@pytest.mark.parametrize("manifest", [None, "name: [\n", "- news\n", b"name: \xff\n"])
def test_an_agent_manifest_that_cannot_be_read_is_only_invalid(tmp_path, capsys, manifest):
    directory = agent(tmp_path / "agents" / "news")
    if manifest is None:
        (directory / "manifest.yaml").unlink()
    else:
        build(directory, {"manifest.yaml": manifest})
    status, out, err = run(capsys, bound(tmp_path), map_file(tmp_path))
    assert (status, err) == (1, "")
    result = line(out)[4]
    assert result.startswith("binding-agent-invalid (")
    assert "mismatch" not in result


def test_a_manifest_that_only_agentdef_reads_is_invalid(tmp_path, capsys, monkeypatch):
    # agentdef takes `Manifest.yaml` where case does not matter. A stand-in that accepts the agent
    # gives the same case on every system.
    directory = agent(tmp_path / "agents" / "news")
    (directory / "manifest.yaml").rename(directory / "Manifest.yaml")
    accepted = SimpleNamespace(valid=True, codes=[])
    monkeypatch.setattr(bindings, "_load_validate", lambda: lambda path: accepted)
    status, out, _ = run(capsys, bound(tmp_path), map_file(tmp_path))
    assert status == 1
    assert line(out)[4] == "binding-agent-invalid (manifest.yaml cannot be read)"


@needs_agentdef
@pytest.mark.parametrize(
    "files, reason",
    [
        ({"agent_md": b"## Role \xff\n"}, "UnicodeDecodeError"),
        ({"manifest_yaml": "name: news\ninstructions: [1]\n"}, "TypeError"),
    ],
)
def test_an_agent_that_makes_validate_raise_is_invalid(tmp_path, capsys, files, reason):
    agent(tmp_path / "agents" / "news", **files)
    status, out, err = run(capsys, bound(tmp_path), map_file(tmp_path))
    assert (status, err) == (1, "")
    assert line(out)[4] == f"binding-agent-invalid (validate raised {reason})"


@needs_agentdef
@pytest.mark.parametrize(
    "binding",
    [
        "",
        "- agentdef:news\n",
        "role: analyst\n",
        "agent: [\n",
        "agent: 7\n",
        "agent:\n",
        "agent: news\n",
        "agent: 'agentdef:'\n",
        "agent: ':news'\n",
        "agent: 'agentdef:  '\n",
        b"agent: agentdef:news \xff\n",
    ],
)
def test_binding_malformed(tmp_path, capsys, binding):
    agent(tmp_path / "agents" / "news")
    status, out, err = run(capsys, bound(tmp_path, binding), map_file(tmp_path))
    assert (status, err) == (1, "")
    fields = line(out)
    assert fields[3] == "-"
    assert fields[4].startswith("binding-malformed (")
    assert "'bindings/default.yaml'" in fields[4]


@needs_agentdef
@pytest.mark.parametrize(
    "entry",
    [
        "bindings/absent.yaml",
        "bindings",
        "Bindings/default.yaml",
        "bindings\\default.yaml",
        "../outside.yaml",
        "7",
        "''",
    ],
)
def test_a_binding_entry_that_names_no_readable_file_is_malformed(tmp_path, capsys, entry):
    agent(tmp_path / "agents" / "news")
    build(tmp_path, {"outside.yaml": BINDING})
    package = bound(tmp_path, manifest=f"bindings: [{entry}]\n")
    status, out, _ = run(capsys, package, map_file(tmp_path))
    assert status == 1
    fields = line(out)
    assert fields[1:4] == ["-", "-", "-"]
    assert fields[4].startswith("binding-malformed (")


@needs_agentdef
@pytest.mark.parametrize("manifest", ["bindings: bindings/default.yaml\n", "bindings:\n"])
def test_bindings_that_is_not_a_list_is_malformed(tmp_path, capsys, manifest):
    status, out, _ = run(capsys, bound(tmp_path, manifest=manifest), map_file(tmp_path))
    assert status == 1
    assert line(out)[4] == "binding-malformed (`bindings` of the manifest is not a list)"


@needs_agentdef
@pytest.mark.parametrize("manifest", ["", "bindings: []\n", "bindings: [bindings/human.yaml]\n"])
def test_no_agentdef_binding(tmp_path, capsys, manifest):
    package = mission(tmp_path / "pkg", manifest, {"bindings/human.yaml": "agent: human:ann\n"})
    status, out, _ = run(capsys, package, map_file(tmp_path))
    assert status == 1
    assert out.splitlines()[-1] == "no-agentdef-binding: no `agentdef:` binding, nothing was checked"


@needs_agentdef
def test_no_agentdef_binding_is_not_added_to_another_error(tmp_path, capsys):
    status, out, _ = run(capsys, bound(tmp_path, "agent: 7\n"), map_file(tmp_path))
    assert status == 1
    assert "no-agentdef-binding" not in out


# --- Campaigns and scope --------------------------------------------------------------------


def two_missions(tmp_path: Path, first: str, second: str) -> Path:
    files = {}
    for name, manifest in (("one", first), ("two", second)):
        files[f"missions/{name}/manifest.yaml"] = f"name: {name}\n{manifest}"
        files[f"missions/{name}/mission.md"] = "## Objective\n"
    files["missions/one/bindings/default.yaml"] = BINDING
    files["missions/two/bindings/default.yaml"] = BINDING
    return campaign(tmp_path / "camp", "missions: [missions/one, missions/two, ./missions/two]\n", files)


@needs_agentdef
def test_a_campaign_checks_every_listed_mission(tmp_path, capsys):
    agent(tmp_path / "agents" / "news")
    status, out, _ = run(capsys, two_missions(tmp_path, MANIFEST, MANIFEST), map_file(tmp_path))
    assert status == 0
    assert [text.split(" | ")[0] for text in out.splitlines()] == ["one", "two"]


@needs_agentdef
def test_a_mission_without_agentdef_binding_does_not_fail_if_another_was_checked(tmp_path, capsys):
    agent(tmp_path / "agents" / "news")
    status, out, _ = run(capsys, two_missions(tmp_path, "", MANIFEST), map_file(tmp_path))
    assert status == 0
    assert line(out)[0] == "two"


@needs_agentdef
def test_a_nested_mission_may_list_a_binding_of_its_campaign(tmp_path, capsys):
    agent(tmp_path / "agents" / "news")
    root = two_missions(tmp_path, "bindings: [../../shared.yaml]\n", "")
    build(root, {"shared.yaml": BINDING})
    status, out, _ = run(capsys, root / "missions" / "one", map_file(tmp_path))
    assert status == 0
    assert line(out)[4] == "valid"


@needs_agentdef
@pytest.mark.parametrize(
    "entry", ["missions/absent", "Missions/one", "../pkg", "7", "missions/empty", "missions/one/mission.md"]
)
def test_a_listed_mission_that_cannot_be_read_is_a_usage_error(tmp_path, capsys, entry):
    agent(tmp_path / "agents" / "news")
    bound(tmp_path)
    root = two_missions(tmp_path, MANIFEST, MANIFEST)
    build(root, {"manifest.yaml": f"name: c\nkind: campaign\nmissions: [missions/one, {entry}]\n"})
    build(root, {"missions/empty/": ""})
    status, out, err = run(capsys, root, map_file(tmp_path))
    assert (status, out) == (2, "")
    assert "workdef validate" in err


@needs_agentdef
def test_a_listed_campaign_is_a_usage_error(tmp_path, capsys):
    agent(tmp_path / "agents" / "news")
    root = two_missions(tmp_path, MANIFEST, MANIFEST)
    build(root, {"manifest.yaml": "name: c\nkind: campaign\nmissions: [missions/one, missions/sub]\n"})
    campaign(root / "missions" / "sub", "missions: [missions/hidden]\n")
    status, out, err = run(capsys, root, map_file(tmp_path))
    assert (status, out) == (2, "")
    assert "'missions/sub' is a campaign, not a mission" in err
    assert "workdef validate" in err


@needs_agentdef
def test_missions_that_is_not_a_list_is_a_usage_error(tmp_path, capsys):
    package = campaign(tmp_path / "camp", "missions: missions/one\n")
    status, out, err = run(capsys, package, map_file(tmp_path))
    assert (status, out) == (2, "")
    assert "workdef validate" in err


@needs_agentdef
@pytest.mark.parametrize("manifest", [None, "name: [\n", "- m\n"])
def test_a_package_without_a_readable_manifest_is_a_usage_error(tmp_path, capsys, manifest):
    package = build(tmp_path / "pkg", {} if manifest is None else {"manifest.yaml": manifest})
    status, out, err = run(capsys, package, map_file(tmp_path))
    assert (status, out) == (2, "")
    assert "workdef validate" in err


@needs_agentdef
def test_a_package_that_validate_rejects_is_still_checked(tmp_path, capsys):
    agent(tmp_path / "agents" / "news")
    package = build(
        tmp_path / "pkg",
        {"manifest.yaml": f"kind: nothing\n{MANIFEST}", "bindings/default.yaml": BINDING},
    )
    status, out, _ = run(capsys, package, map_file(tmp_path))
    assert status == 0
    assert line(out)[0] == "pkg"


# --- Output ---------------------------------------------------------------------------------


@needs_agentdef
def test_a_name_from_a_file_cannot_forge_a_line_or_a_column(tmp_path, capsys):
    agent(tmp_path / "agents" / "news", name='"x\\nm | r | agentdef:y | p | valid"')
    binding = 'role: "a | valid\\nb"\nagent: "agentdef:n\\nm | valid"\n'
    package = mission(
        tmp_path / "pkg",
        "bindings: [bindings/default.yaml, bindings/other.yaml]\n",
        {"bindings/default.yaml": binding, "bindings/other.yaml": BINDING},
    )
    status, out, _ = run(capsys, package, map_file(tmp_path))
    assert status == 1
    lines = out.splitlines()
    assert len(lines) == 2
    assert [len(text.split(" | ")) for text in lines] == [5, 5]
    assert lines[0].endswith(" | binding-not-in-map")
    assert "binding-name-mismatch" in lines[1]


@needs_agentdef
def test_output_that_cannot_be_encoded_is_escaped(tmp_path):
    package = bound(tmp_path, 'role: "\\u65e5"\nagent: agentdef:news\n')
    env = {**os.environ, "PYTHONIOENCODING": "cp1252:strict"}
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(SOURCE), os.environ.get("PYTHONPATH")]))
    command = [sys.executable, "-m", "workdef.cli", "check-bindings", str(package)]
    done = subprocess.run([*command, "--map", str(map_file(tmp_path))], capture_output=True, env=env)
    assert done.stderr == b""
    assert done.returncode == 1
    assert b"| \\u65e5 | agentdef:news |" in done.stdout


# --- Usage errors ---------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["absent", "file.md"])
def test_no_such_path_is_a_usage_error(tmp_path, capsys, name):
    build(tmp_path, {"file.md": "x"})
    status, out, err = run(capsys, tmp_path / name, map_file(tmp_path))
    assert (status, out) == (2, "")
    assert "not a directory" in err


def test_a_missing_map_is_a_usage_error(tmp_path, capsys):
    status, out, err = run(capsys, bound(tmp_path), tmp_path / "absent.yaml")
    assert (status, out) == (2, "")
    assert "map" in err


def test_the_map_option_is_required(tmp_path):
    with pytest.raises(SystemExit) as exit_info:
        main(["check-bindings", str(tmp_path)])
    assert exit_info.value.code == 2


@pytest.mark.parametrize(
    "text",
    [
        "",
        "agentdef: [\n",
        "- agentdef\n",
        "other: {}\n",
        "agentdef:\n",
        "agentdef: [news]\n",
        "agentdef:\n  7: agents/news\n",
        "agentdef:\n  news: 7\n",
        "agentdef:\n  news:\n",
        "agentdef:\n  news: ''\n",
        "agentdef:\n  news: /agents/news\n",
        "agentdef:\n  news: C:/agents/news\n",
        "agentdef:\n  news: agents\\news\n",
        b"agentdef: {} # \xff\n",
    ],
)
def test_a_malformed_map_is_a_usage_error(tmp_path, capsys, text):
    status, out, err = run(capsys, bound(tmp_path), map_file(tmp_path, text))
    assert (status, out) == (2, "")
    assert "map" in err


# --- Without agentdef -----------------------------------------------------------------------


def blocked(module: str, *arguments: str) -> subprocess.CompletedProcess:
    """Run the command in a process where `module` cannot be imported."""
    code = (
        f"import sys; sys.modules[{module!r}] = None\n"
        f"sys.path.insert(0, {str(SOURCE)!r})\n"
        "from workdef.cli import main\n"
        "sys.exit(main(sys.argv[1:]))\n"
    )
    return subprocess.run([sys.executable, "-c", code, *arguments], capture_output=True, text=True)


def test_validate_works_without_agentdef(tmp_path):
    done = blocked("agentdef", "validate", str(bound(tmp_path)))
    assert (done.returncode, done.stderr) == (0, "")
    assert done.stdout.rstrip().endswith(": PASS")


def test_without_agentdef_the_check_is_a_usage_error(tmp_path):
    done = blocked("agentdef", "check-bindings", str(bound(tmp_path)), "--map", str(map_file(tmp_path)))
    assert (done.returncode, done.stdout) == (2, "")
    assert "agentdef is not available" in done.stderr
    assert "Traceback" not in done.stderr


@needs_agentdef
def test_without_jsonschema_the_check_is_a_usage_error(tmp_path):
    done = blocked("jsonschema", "check-bindings", str(bound(tmp_path)), "--map", str(map_file(tmp_path)))
    assert (done.returncode, done.stdout) == (2, "")
    assert "agentdef is not available" in done.stderr
    assert "Traceback" not in done.stderr
