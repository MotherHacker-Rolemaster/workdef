"""Build WorkDef packages in a temporary directory and run one rule on them."""

from __future__ import annotations

from pathlib import Path

from workdef import rules

OBJECTIVE = "# Title\n\n## Objective\n\nDo the thing.\n"


def build(root: Path, files: dict[str, str | bytes]) -> Path:
    """Write `files` under `root`. A name ending in `/` is an empty directory."""
    root.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        path = root / name
        if name.endswith("/"):
            path.mkdir(parents=True, exist_ok=True)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
    return root


def mission(root: Path, manifest: str = "", files: dict[str, str | bytes] | None = None) -> Path:
    return build(root, {"manifest.yaml": f"name: m\n{manifest}", "mission.md": OBJECTIVE, **(files or {})})


def campaign(root: Path, manifest: str = "", files: dict[str, str | bytes] | None = None) -> Path:
    head = "name: c\nkind: campaign\n"
    return build(root, {"manifest.yaml": head + manifest, "campaign.md": OBJECTIVE, **(files or {})})


def rule(number: int) -> rules.Registered:
    return next(entry for entry in rules.RULES if entry.number == number)


def codes(number: int, root: Path) -> list[str]:
    return [error.code for error in rule(number)(root)]


# Rules 10-14 and `spec_version` (I3, I4): the manifest lines for which they run and do not run.
PLAN_RULES_APPLY = ('spec_version: "0.3"\n', "spec_version: 0.3\n", "")
PLAN_RULES_DO_NOT_APPLY = (
    'spec_version: "0.1"\n',
    'spec_version: "0.2"\n',
    "spec_version: 0.2\n",
    'spec_version: "9"\n',
    "spec_version:\n",
)
