"""Check that the `agentdef:` bindings of a mission or a campaign resolve.

The command is not part of validation: SPEC.md 4.8 says that validators MUST NOT require bindings to
resolve. It follows decision 0012 of the umbrella repository, and its codes are not those of the
specification. A map file leads from an agent name to its directory. `agentdef` is imported only
here, when the check runs.
"""

from __future__ import annotations

import os
import posixpath
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import yaml

from workdef import rules

CODES = (
    "binding-not-in-map",
    "binding-path-missing",
    "binding-name-mismatch",
    "binding-agent-invalid",
    "binding-malformed",
    "no-agentdef-binding",
)
SCHEME = "agentdef"


class UsageError(Exception):
    """The check cannot run: exit code 2."""


@dataclass(frozen=True)
class Problem:
    code: str
    detail: str = ""

    def __str__(self) -> str:
        return f"{self.code} ({self.detail})" if self.detail else self.code


@dataclass(frozen=True)
class Binding:
    """What was found about one entry of `bindings:`. None is shown as `-`."""

    mission: str
    role: object = None
    agent: str | None = None
    path: str | None = None
    problems: tuple[Problem, ...] = ()
    checked: bool = True

    def line(self) -> str:
        fields = [_field(value) for value in (self.mission, self.role, self.agent, self.path)]
        if self.problems:
            result = _escaped(", ".join(map(str, self.problems)))
        else:
            result = "valid" if self.checked else "not checked"
        return " | ".join([*fields, result])


@dataclass(frozen=True)
class Report:
    bindings: tuple[Binding, ...]

    @property
    def nothing_checked(self) -> bool:
        """No `agentdef:` binding and no other error."""
        return not any(entry.problems or entry.checked for entry in self.bindings)

    @property
    def valid(self) -> bool:
        return not self.nothing_checked and not any(entry.problems for entry in self.bindings)

    def lines(self) -> list[str]:
        lines = [entry.line() for entry in self.bindings]
        if self.nothing_checked:
            lines.append("no-agentdef-binding: no `agentdef:` binding, nothing was checked")
        return lines


# --- Output ---------------------------------------------------------------------------------


def _escaped(text: str) -> str:
    """`text` with no character that could start a new line or a new column."""
    text = "".join(c if c.isprintable() else repr(c)[1:-1] for c in text)
    return text.replace("|", "\\x7c")


def _field(value: object) -> str:
    """A column of the output. A string that could be read as something else is quoted."""
    if value is None:
        return "-"
    if isinstance(value, str) and value and value == value.strip() and value.isprintable():
        if "|" not in value:
            return value
    return _escaped(rules._show(value))


# --- Input ----------------------------------------------------------------------------------


def _load_map(path: Path) -> tuple[Path, dict[str, str]]:
    """The directory of the map file, and the map from agent name to relative path."""
    if not path.is_file():
        raise UsageError(f"no map file: {path}")
    text = rules._read(path)
    if text is None:
        raise UsageError(f"malformed map {path}: it cannot be read as UTF-8 text")
    try:
        data = yaml.safe_load(text)
    except Exception as error:  # PyYAML also raises ValueError, KeyError, RecursionError...
        raise UsageError(f"malformed map {path}: {' '.join(str(error).split())}") from None
    agents = data.get(SCHEME) if isinstance(data, dict) else None
    if not isinstance(agents, dict):
        raise UsageError(f"malformed map {path}: no `{SCHEME}:` mapping")
    for name, value in agents.items():
        if not (isinstance(name, str) and rules._is_text(value)):
            raise UsageError(f"malformed map {path}: a name or a path is not a string")
        if value.startswith("/") or rules._DRIVE.match(value) or "\\" in value:
            raise UsageError(f"malformed map {path}: {value!r} is not a relative path with `/`")
    return rules._real(path.absolute().parent), agents


def _load_validate() -> Callable:
    try:
        from agentdef.validation.validate import validate
    except (Exception, SystemExit) as error:  # it calls sys.exit(1) without jsonschema
        raise UsageError(
            f"agentdef is not available ({type(error).__name__}: {error}); install a clone of it with "
            "`pip install -e <clone>`"
        ) from None
    return validate


def _unreadable(what: str) -> UsageError:
    return UsageError(f"{what}; run `workdef validate` on the package")


def _missions(root: Path) -> Iterator[tuple[Path, dict]]:
    """The package if it is a mission, or every listed mission of a campaign, with its manifest."""
    data = rules._manifest(root)
    if data is None:
        raise _unreadable(f"no readable manifest.yaml in {root}")
    if data.get("kind") != "campaign":
        yield root, data
        return
    entries = data.get("missions", [])
    if not isinstance(entries, list):
        raise _unreadable("`missions` of the campaign is not a list")
    base, limit, upward = rules._scope(root, data)
    seen = set()
    for entry in entries:
        if not rules._is_text(entry):
            raise _unreadable("an entry of `missions` is not a non-empty string")
        if posixpath.normpath(entry) in seen:
            continue
        seen.add(posixpath.normpath(entry))
        directory = None if rules._escapes(entry, base, limit, upward) else rules._lookup(base, entry)
        manifest = None
        if directory is not None and os.path.isdir(directory):
            manifest = rules._manifest(directory)
        if manifest is None:
            raise _unreadable(f"the listed mission {entry!r} cannot be read")
        if manifest.get("kind") == "campaign":  # not a mission (I6), and its own would be left out
            raise _unreadable(f"the listed entry {entry!r} is a campaign, not a mission")
        yield directory, manifest


# --- Check ----------------------------------------------------------------------------------


def _read_binding(base: Path, limit: Path, upward: bool, entry: object) -> tuple[dict, str | None]:
    """The binding file that an entry names, and why it is malformed, or None."""
    if not rules._is_text(entry):
        return {}, f"an entry of `bindings` is {rules._show(entry)}, not a non-empty string"
    if rules._escapes(entry, base, limit, upward):
        return {}, f"{entry!r} leaves the package root"  # and it is not looked up
    target = rules._lookup(base, entry)
    if target is None or not os.path.isfile(target):
        return {}, f"no file {entry!r}"
    text = rules._read(target)
    if text is None:
        return {}, f"{entry!r} cannot be read as UTF-8 text"
    try:
        data = yaml.safe_load(text)
    except Exception as error:
        return {}, f"{entry!r} is not YAML: {' '.join(str(error).split())}"
    if not isinstance(data, dict):
        return {}, f"{entry!r} is not a mapping"
    if "agent" not in data:
        return data, f"{entry!r} has no `agent`"
    agent = data["agent"]
    if isinstance(agent, str):
        scheme, _, name = agent.partition(":")
        if scheme.strip() and name.strip():
            return data, None
    return data, f"{entry!r}: agent is {rules._show(agent)}, not scheme:name"


def _check_agent(directory: Path, name: str, validate: Callable) -> Iterator[Problem]:
    """The problems of the agent in `directory`, asked for as `name`."""
    manifest = rules._load(directory)[0]
    if manifest is not None and manifest.get("name") != name:
        found = manifest.get("name")
        detail = "has no name" if found is None else f"says {rules._show(found)}"
        yield Problem("binding-name-mismatch", f"the manifest {detail}")
    try:
        result = validate(str(directory))
        codes = None if result.valid else ", ".join(dict.fromkeys(result.codes))
    except Exception as error:  # content that it does not expect, such as a file that is not UTF-8
        codes = f"validate raised {type(error).__name__}"
    if codes is None and manifest is None:  # without it the name was not checked
        codes = "manifest.yaml cannot be read"
    if codes is not None:
        yield Problem("binding-agent-invalid", codes)


def _check_binding(
    mission: str,
    data: dict,
    problem: str | None,
    map_base: Path,
    agents: dict[str, str],
    validate: Callable,
) -> Binding:
    role = data.get("role")
    if problem:
        return Binding(mission, role, problems=(Problem("binding-malformed", problem),))
    agent = data["agent"]
    scheme, _, name = agent.partition(":")
    if scheme != SCHEME:
        return Binding(mission, role, agent, checked=False)
    if name not in agents:
        return Binding(mission, role, agent, problems=(Problem("binding-not-in-map"),))
    target = rules._lookup(map_base, agents[name])
    if target is None or not os.path.isdir(target):
        expected = os.path.normpath(map_base / agents[name])
        return Binding(mission, role, agent, expected, (Problem("binding-path-missing"),))
    directory = rules._real(target)
    return Binding(mission, role, agent, str(directory), tuple(_check_agent(directory, name, validate)))


def _check_mission(
    root: Path, data: dict, map_base: Path, agents: dict[str, str], validate: Callable
) -> Iterator[Binding]:
    base, limit, upward = rules._scope(root, data)
    mission = data["name"] if rules._is_text(data.get("name")) else base.name
    if "bindings" not in data:
        return
    entries = data["bindings"]
    if not isinstance(entries, list):
        problem = Problem("binding-malformed", "`bindings` of the manifest is not a list")
        yield Binding(mission, problems=(problem,))
        return
    seen = set()
    for entry in entries:
        if isinstance(entry, str):
            if posixpath.normpath(entry) in seen:
                continue
            seen.add(posixpath.normpath(entry))
        binding, problem = _read_binding(base, limit, upward, entry)
        yield _check_binding(mission, binding, problem, map_base, agents, validate)


def check(path: str | Path, map_path: str | Path) -> Report:
    """Check the bindings of the mission or campaign in `path`. Raises UsageError."""
    root = Path(path)
    if not root.is_dir():
        raise UsageError(f"not a directory: {path}")
    map_base, agents = _load_map(Path(map_path))
    validate = _load_validate()
    return Report(
        tuple(
            entry
            for directory, data in _missions(root)
            for entry in _check_mission(directory, data, map_base, agents, validate)
        )
    )
