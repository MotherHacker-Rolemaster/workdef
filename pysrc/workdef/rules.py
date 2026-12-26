"""Validation rules of `spec/SPEC.md` section 5.

Each rule is a function that takes the package directory and returns the coded errors it found.
`RULES` registers each one with its number and its codes. The interpretations I1-I10 that the
functions follow are in `spec/REVIEW-0.3.md`. Rules 10-14 apply from `spec_version` 0.3 (I4).
"""

from __future__ import annotations

import os
import posixpath
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path

import yaml

SPEC_RULE_COUNT = 14

KINDS = ("mission", "campaign")
SPEC_VERSIONS = ("0.1", "0.2", "0.3")
STRING_FIELDS = ("name", "description")
LIST_FIELDS = ("tasks", "roles", "bindings", "variants", "missions", "inputs", "outputs")
CAMPAIGN_CONTEXT = ("context", "stakeholders", "sites", "reference")

_OBJECTIVE = re.compile(r" {0,3}##?[ \t]+objective(?:[ \t]+#+)?[ \t]*$", re.IGNORECASE | re.ASCII)
_FENCE_OPEN = re.compile(r" {0,3}(`{3,}(?=[^`]*$)|~{3,})")
_FENCE_CLOSE = re.compile(r" {0,3}(`{3,}|~{3,})[ \t]*$")
_DRIVE = re.compile(r"[A-Za-z]:")


@dataclass(frozen=True)
class Error:
    code: str
    message: str
    rule: int | None = field(default=None, compare=False)


Rule = Callable[[Path], list[Error]]


@dataclass(frozen=True)
class Registered:
    """A rule with its number and the codes it can report.

    `for_missions` is false for a rule that rule 8 does not run on the missions of a campaign.
    """

    number: int
    codes: tuple[str, ...]
    check: Rule
    for_missions: bool = True

    def __call__(self, root: Path) -> list[Error]:
        errors = []
        for error in self.check(root):
            # An error that already has a number comes from another rule, run by rule 8.
            if error.rule is None:
                if error.code not in self.codes:
                    raise AssertionError(f"rule {self.number} does not declare the code {error.code}")
                error = replace(error, rule=self.number)
            errors.append(error)
        return errors


# --- Files and manifest ---------------------------------------------------------------------


def _has_entry(directory: Path, name: str) -> bool:
    """Whether `directory` has an entry with exactly this name, also where case does not matter."""
    try:
        return name in os.listdir(directory)
    except (OSError, ValueError):
        return False


def _is_file(directory: Path, name: str) -> bool:
    return _has_entry(directory, name) and os.path.isfile(directory / name)


def _is_dir(directory: Path, name: str) -> bool:
    return _has_entry(directory, name) and os.path.isdir(directory / name)


def _real(path: Path) -> Path:
    return Path(os.path.realpath(path))


def _read(path: Path) -> str | None:
    """The text of a UTF-8 file, with or without BOM, or None if it cannot be read as such."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return None


def _load(root: Path) -> tuple[dict | None, Error | None]:
    """The manifest as a mapping, or the error that rule 2 reports for it."""
    if not _is_file(root, "manifest.yaml"):
        return None, Error("missing-manifest", "manifest.yaml does not exist")
    try:
        data = yaml.safe_load((root / "manifest.yaml").read_text(encoding="utf-8-sig"))
    except Exception as error:  # PyYAML also raises ValueError, KeyError, RecursionError...
        reason = " ".join(str(error).split())
        return None, Error("invalid-yaml", f"manifest.yaml cannot be read: {reason}")
    if not isinstance(data, dict):
        return None, Error("invalid-yaml", "manifest.yaml is not a mapping")
    return data, None


def _manifest(root: Path) -> dict | None:
    return _load(root)[0]


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _show(value: object) -> str:
    """A value of the manifest, for a message. Only strings and floats are written out."""
    if isinstance(value, (str, float)):
        return repr(value)
    return f"a value of type {type(value).__name__}"


def _has_objective(text: str) -> bool:
    """An H1 or H2 `Objective` heading outside code fences (I1)."""
    fence = ""
    for line in text.split("\n"):
        if fence:
            close = _FENCE_CLOSE.match(line)
            if close and close[1].startswith(fence):
                fence = ""
        elif opening := _FENCE_OPEN.match(line):
            fence = opening[1]
        elif _OBJECTIVE.match(line):
            return True
    return False


# --- References -----------------------------------------------------------------------------


def _references(data: dict) -> Iterator[tuple[str, str | None]]:
    """The references of the fields of rule 4, as (field, path). None is an entry that is no path.

    A `tasks` entry with no path is left out: its shape belongs to rule 10.
    """
    for name in ("tasks", "bindings", "variants", "missions"):
        entries = data.get(name)
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if name == "tasks" and isinstance(entry, dict):
                entry = entry.get("path")
            if _is_text(entry):
                yield name, entry
            elif name != "tasks":
                yield name, None


def _campaign_root(directory: Path) -> Path | None:
    """The outermost campaign that holds this real directory under its `missions/`, or None."""
    found = None
    for ancestor in directory.parents:
        holder = ancestor.parent
        if holder == ancestor or not _has_entry(holder, "missions"):
            continue
        try:
            is_missions = os.path.samefile(holder / "missions", ancestor)
        except OSError:
            continue
        if is_missions and (_manifest(holder) or {}).get("kind") == "campaign":
            found = holder
    return found


def _scope(root: Path, data: dict) -> tuple[Path, Path, bool]:
    """Real package directory, outermost package root, and whether `..` is permitted."""
    base = _real(root)
    campaign = None if data.get("kind") == "campaign" else _campaign_root(base)
    return base, campaign or base, campaign is not None


def _escapes(reference: str, base: Path, limit: Path, upward: bool) -> bool:
    """Whether a reference breaks rule 5.

    The file system only sees the parts that exist under exactly that name, to follow their links.
    The others are counted, so that no system can read them as a drive, a root or a separator (I9).
    """
    if reference.startswith("/") or _DRIVE.match(reference):
        return True
    parts = [part for part in reference.split("/") if part not in ("", ".")]
    if not upward and ".." in parts:
        return True
    current, unknown = base, 0
    for part in parts:
        if part == "..":
            if unknown:
                unknown -= 1
            else:
                current = current.parent
        elif not unknown and "\\" not in part and _has_entry(current, part):
            current = _real(current / part)
        else:
            unknown += 1
    return not current.is_relative_to(limit)


def _lookup(base: Path, reference: str) -> Path | None:
    """The path that a relative reference names, matching the case of every part, or None."""
    if "\\" in reference:
        return None
    current = base
    for part in reference.split("/"):
        if part == "..":
            current = _real(current).parent
        elif part not in ("", "."):
            if not _has_entry(current, part):
                return None
            current = current / part
    return current


# --- Tasks and versions ---------------------------------------------------------------------


def _plan_manifest(root: Path) -> dict | None:
    """The manifest, if it can be read and its `spec_version` has rules 10-14 (I3, I4, I8)."""
    data = _manifest(root)
    if data is None:
        return None
    version = data.get("spec_version", "0.3")
    return data if isinstance(version, (str, float)) and str(version) == "0.3" else None


@dataclass(frozen=True)
class _Task:
    """What rules 11-13 read of a `tasks` entry. A key that rule 10 rejects is left empty."""

    path: str
    depends_on: tuple[str, ...] = ()
    role: str | None = None


def _parse_task(entry: object) -> tuple[_Task | None, list[str]]:
    """A `tasks` entry as rules 11-13 read it, or None, and what rule 10 rejects in it."""
    if _is_text(entry):
        return _Task(entry), []
    if not isinstance(entry, dict):
        return None, [f"{_show(entry)} is not a non-empty string or a mapping"]
    problems = []
    path = entry.get("path")
    if not _is_text(path):
        problems.append("no non-empty string `path`")
    depends_on = entry.get("depends_on", [])
    if not isinstance(depends_on, list) or not all(isinstance(item, str) for item in depends_on):
        problems.append("`depends_on` is not a list of strings")
        depends_on = []
    role = entry.get("role")
    if "role" in entry and not isinstance(role, str):
        problems.append("`role` is not a string")
        role = None
    if "milestone" in entry and not isinstance(entry["milestone"], bool):
        problems.append("`milestone` is not a boolean")
    return (_Task(path, tuple(depends_on), role) if _is_text(path) else None), problems


def _task_entries(data: dict) -> list[object]:
    entries = data.get("tasks")
    return entries if isinstance(entries, list) else []  # any other type belongs to rule 6


def _tasks(data: dict) -> list[_Task]:
    return [task for task, _ in map(_parse_task, _task_entries(data)) if task]


def _normal(path: str) -> str:
    """A path as it is compared (I5). The empty string stays apart from `.`."""
    return posixpath.normpath(path) if path else path


def _cycle(graph: dict[str, list[str]]) -> list[str] | None:
    """The first cycle of the graph in the order of its lists, closed, or None.

    The search keeps its own stack, so a long chain does not reach the recursion limit.
    """
    done: set[str] = set()
    for start in graph:
        if start in done:
            continue
        trail, on_trail = [start], {start}
        pending = [iter(graph[start])]
        while pending:
            node = next(pending[-1], None)
            if node is None:
                pending.pop()
                finished = trail.pop()
                on_trail.remove(finished)
                done.add(finished)
            elif node in on_trail:
                return [*trail[trail.index(node) :], node]
            elif node not in done:
                trail.append(node)
                on_trail.add(node)
                pending.append(iter(graph[node]))
    return None


# --- Rules ----------------------------------------------------------------------------------


def rule_01(root: Path) -> list[Error]:
    data = _manifest(root)
    if data is None:  # either root file will do (I8)
        names = [name for name in ("mission.md", "campaign.md") if _is_file(root, name)]
        missing = "mission"
    else:
        missing = "campaign" if data.get("kind") == "campaign" else "mission"
        names = [f"{missing}.md"] if _is_file(root, f"{missing}.md") else []
    if not names:
        return [Error(f"missing-{missing}-md", f"{missing}.md does not exist")]
    if any(_has_objective(_read(root / name) or "") for name in names):
        return []
    return [Error("missing-objective", f"{names[0]} has no Objective section in readable UTF-8 text")]


def rule_02(root: Path) -> list[Error]:
    data, error = _load(root)
    if error:
        return [error]
    if not _is_text(data.get("name")):
        return [Error("missing-name", "manifest.yaml has no non-empty string `name`")]
    return []


def rule_03(root: Path) -> list[Error]:
    data = _manifest(root) or {}
    if "kind" in data and data["kind"] not in KINDS:
        return [Error("invalid-kind", f"kind is {_show(data['kind'])}, not `mission` or `campaign`")]
    return []


def rule_04(root: Path) -> list[Error]:
    data = _manifest(root)
    if data is None:
        return []
    base, limit, upward = _scope(root, data)
    errors = []
    for name, reference in _references(data):
        if reference is None:
            errors.append(Error("missing-reference", f"{name}: an entry is not a non-empty string"))
            continue
        if _escapes(reference, base, limit, upward):
            continue  # rule 5 reports it, and it is not looked up (I9)
        target = _lookup(base, reference)
        exists = os.path.isdir if name == "missions" else os.path.isfile
        if target is None or not exists(target):
            kind = "directory" if name == "missions" else "file"
            errors.append(Error("missing-reference", f"{name}: no {kind} {reference!r}"))
    return errors


def rule_05(root: Path) -> list[Error]:
    data = _manifest(root)
    if data is None:
        return []
    base, limit, upward = _scope(root, data)
    return [
        Error("reference-escapes-root", f"{name}: {reference!r} leaves the package root")
        for name, reference in _references(data)
        if reference is not None and _escapes(reference, base, limit, upward)
    ]


def rule_06(root: Path) -> list[Error]:
    data = _manifest(root) or {}
    return [
        Error("schema-violation", f"{name} is {_show(data[name])}, not a {label}")
        for names, expected, label in ((STRING_FIELDS, str, "string"), (LIST_FIELDS, list, "list"))
        for name in names
        if name in data and not isinstance(data[name], expected)
    ]


def rule_07(root: Path) -> list[Error]:
    data = _manifest(root) or {}
    if "spec_version" not in data:
        return []
    version = data["spec_version"]
    # I4: an unquoted 0.3 is a float. Nothing else is turned into text.
    if isinstance(version, (str, float)) and str(version) in SPEC_VERSIONS:
        return []
    known = ", ".join(SPEC_VERSIONS)
    return [Error("unsupported-spec-version", f"spec_version is {_show(version)}, not one of {known}")]


def rule_08(root: Path) -> list[Error]:
    data = _manifest(root) or {}
    if data.get("kind") != "campaign" or not isinstance(data.get("missions"), list):
        return []
    errors = []
    listed = dict.fromkeys(posixpath.normpath(entry) for entry in data["missions"] if _is_text(entry))
    for name in listed:
        directory = None
        if "\\" not in name and name.startswith("missions/"):
            directory = _lookup(_real(root), name)
        inside: list[Error] = []
        if directory is None or not os.path.isdir(directory):
            reason = "is not a directory under missions/"
        elif (_manifest(directory) or {}).get("kind") == "campaign":
            reason = "is a campaign"
        else:
            inside = [error for entry in RULES if entry.for_missions for error in entry(directory)]
            reason = "is not a valid mission"
            if not inside:
                continue
        errors.append(Error("invalid-mission", f"{name!r} {reason}"))
        errors += [replace(error, message=f"{name!r}: {error.message}") for error in inside]
    return errors


def rule_09(root: Path) -> list[Error]:
    data = _manifest(root)
    if data is None or data.get("kind") == "campaign" or _campaign_root(_real(root)) is None:
        return []
    return [
        Error("duplicated-campaign-context", f"{name}/ belongs to the campaign, not to a nested mission")
        for name in CAMPAIGN_CONTEXT
        if _is_dir(root, name)
    ]


def rule_10(root: Path) -> list[Error]:
    data = _plan_manifest(root) or {}
    return [
        Error("invalid-task-entry", f"tasks entry {position}: {problem}")
        for position, entry in enumerate(_task_entries(data), start=1)
        for problem in _parse_task(entry)[1]
    ]


def rule_11(root: Path) -> list[Error]:
    tasks = _tasks(_plan_manifest(root) or {})
    listed = {_normal(task.path) for task in tasks}
    graph: dict[str, dict[str, None]] = {}  # a dict as an ordered set
    errors = {}
    for task in tasks:
        name = _normal(task.path)
        dependencies = graph.setdefault(name, {})  # a path listed twice adds them up (I7)
        for written in task.depends_on:
            dependency = _normal(written)
            if dependency in listed:
                dependencies[dependency] = None
            else:
                message = f"tasks: {task.path!r} depends on {written!r}, which is not listed"
                errors.setdefault((name, dependency), Error("unknown-dependency", message))
    found = list(errors.values())
    cycle = _cycle({name: list(dependencies) for name, dependencies in graph.items()})
    if cycle:
        path = " -> ".join(map(repr, cycle))
        found.append(Error("dependency-cycle", f"tasks: each depends on the next one: {path}"))
    return found


def rule_12(root: Path) -> list[Error]:
    data = _plan_manifest(root) or {}
    roles = data.get("roles")
    declared = {
        entry["name"]
        for entry in (roles if isinstance(roles, list) else [])
        if isinstance(entry, dict) and isinstance(entry.get("name"), str)
    }
    errors = {}  # by task and role, so that a task listed twice is reported once
    for task in _tasks(data):
        if task.role is not None and task.role not in declared:
            message = f"tasks: {task.path!r} has the role {task.role!r}, not declared under `roles`"
            errors.setdefault((_normal(task.path), task.role), Error("undeclared-role", message))
    return list(errors.values())


def rule_13(root: Path) -> list[Error]:
    data = _plan_manifest(root)
    if data is None:
        return []
    base, limit, upward = _scope(root, data)
    errors = {}  # by file, so that one listed twice is reported once
    for task in _tasks(data):
        if _escapes(task.path, base, limit, upward):
            continue  # rule 5 reports it
        target = _lookup(base, task.path)
        if target is None or not os.path.isfile(target):
            continue  # rule 4 reports it
        if not _has_objective(_read(target) or ""):
            message = f"tasks: {task.path!r} has no Objective section in readable UTF-8 text"
            errors.setdefault(_real(target), Error("missing-task-objective", message))
    return list(errors.values())


def rule_14(root: Path) -> list[Error]:
    if _plan_manifest(root) is None or not _is_file(root, "plan.md"):
        return []
    try:
        content = (root / "plan.md").read_bytes()
    except OSError:
        return [Error("empty-plan", "plan.md cannot be read")]
    try:
        text = content.decode("utf-8-sig")
    except UnicodeError:
        return []  # not text that can be judged empty: it has content
    return [] if text.strip() else [Error("empty-plan", "plan.md is empty")]


RULES: tuple[Registered, ...] = (
    Registered(1, ("missing-mission-md", "missing-campaign-md", "missing-objective"), rule_01),
    Registered(2, ("missing-manifest", "invalid-yaml", "missing-name"), rule_02),
    Registered(3, ("invalid-kind",), rule_03),
    Registered(4, ("missing-reference",), rule_04),
    Registered(5, ("reference-escapes-root",), rule_05),
    Registered(6, ("schema-violation",), rule_06),
    Registered(7, ("unsupported-spec-version",), rule_07),
    Registered(8, ("invalid-mission",), rule_08, for_missions=False),
    Registered(9, ("duplicated-campaign-context",), rule_09),
    Registered(10, ("invalid-task-entry",), rule_10),
    Registered(11, ("unknown-dependency", "dependency-cycle"), rule_11),
    Registered(12, ("undeclared-role",), rule_12),
    Registered(13, ("missing-task-objective",), rule_13),
    Registered(14, ("empty-plan",), rule_14),
)
