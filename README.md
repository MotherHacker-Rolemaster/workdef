# WorkDef

**Define the work, not the worker.**

Every AI platform now has a way to define agents — and [AgentDef](https://agentdef.github.io/agentdef/) unifies them. But the *work given to agents* is still defined ad hoc: prompt briefs, tickets, SOP docs, one-off "mission" files. WorkDef is an open specification that captures a unit of demanded work — objective, context, deliverable, constraints, acceptance criteria — in one canonical, human-readable directory, agnostic of which agent (or human) executes it.

WorkDef is the demand-side companion to AgentDef:

```
WorkDef  (what is asked)   ──binding──▶   AgentDef  (what the agent is)
```

## Ontology

- **Campaign** — a shared world of context: a client, account, or large program within which missions happen
- **Mission** — a self-contained unit of demanded work with a deliverable
- **Task** — the smallest meaningful unit of work inside a mission
- **Role** — the slot a mission declares, which a binding maps to a concrete agent
- **Plan** — the ordered arrangement of a mission's tasks (dependencies, roles, milestones): manifest `tasks:` as source of truth, optional `plan.md` narrative

The design mirrors tabletop adventure modules: before any adventure, a module describes the world — the land, politics, notable characters, sites of interest, reference tables. Missions are one late chapter; everything before them is the context they assume. Likewise, a client can commission many missions, and none of them re-explains who the client is. Campaign context is written once and inherited by every nested mission.

```
campaign/          the world: context/, stakeholders/, sites/, reference/
└── missions/      the commissioned work — assumes everything above
    └── tasks/     atomic work items
```

## Quick start

The smallest valid mission (standalone missions carry their own context):

```
my-mission/
├── mission.md        # What is demanded (Objective required)
└── manifest.yaml     # name: my-mission
```

Copy [`templates/starter`](templates/starter) for a mission or [`templates/starter-campaign`](templates/starter-campaign) for a campaign world. See [`spec/SPEC.md`](spec/SPEC.md) for the full specification (v0.3, frozen) and [`examples/partner-intelligence-campaign`](examples/partner-intelligence-campaign) for a worked campaign with a nested mission bound to an AgentDef agent.

## Check the bindings

`workdef validate` never looks at whether a binding resolves (SPEC §4.8). A separate command does:

```
workdef check-bindings <path> --map <file>
```

`<path>` is a mission or a campaign. For a campaign, every listed mission is checked. A `bindings:` of the
campaign itself is not looked at: bindings belong to a mission (SPEC §4.8).

The map is a YAML file from agent name to directory. Paths are relative to the map file, with `/`.

```yaml
agentdef:
  twitter-news-analyst: agents/twitter-news-analyst
```

The command needs [AgentDef](https://agentdef.github.io/agentdef/) installed from a clone
(`pip install -e <clone>`). It is not a dependency of this package.

Each binding gives one line, `mission | role | agent | path | result`. An `agentdef:` binding is `valid` when
the name is in the map, the directory exists, the `name` of its manifest is the one asked for and the agent
passes `agentdef validate`. Other schemes, such as `human:` and `service:`, are `not checked` and do not fail.

| Code | Meaning |
|---|---|
| `binding-not-in-map` | The map has no entry for the agent name |
| `binding-path-missing` | The directory that the map gives does not exist, with exactly that case |
| `binding-name-mismatch` | The manifest of the agent has another `name` |
| `binding-agent-invalid` | The agent does not pass `agentdef validate`; its codes follow |
| `binding-malformed` | `bindings:` is not a list or has an entry that is not a string; or a listed file cannot be read, leaves the package root or has no `agent` of the form `scheme:name` |
| `no-agentdef-binding` | No `agentdef:` binding and no other error: nothing was checked |

Exit codes: 0 all resolved, 1 any code above, 2 usage error (no such directory, unreadable manifest, a listed entry of
`missions:` that is not a readable mission, missing or malformed map, `agentdef` not available). The codes are
not those of Appendix A of the specification.

## Scorecard

[`docs/scorecard.md`](docs/scorecard.md) has the validation result of every package under `examples/` and
`templates/`. It is generated; `conformance/` is not in it. From the root of the repository:

```
python tools/scorecard.py
python tools/scorecard.py --check
```

The first writes the file. The second writes nothing and fails if a package fails or if the file is not up to
date. The tool uses the `workdef` of `pysrc/` and needs PyYAML.

Exit codes: 0 done; 1 a package fails, no package is found (nothing is written) or, with `--check`, the file is
not up to date; 2 usage error.

## Pre-commit hook

[`.pre-commit-config.yaml`](.pre-commit-config.yaml) has one hook, which runs `python tools/scorecard.py --check`.
It blocks the commit if a package fails or if `docs/scorecard.md` is not up to date. `git commit` runs it; the
commit that `git merge` makes by itself does not. The check reads the files on disk, so a file that was not
`git add`ed counts as present.

To enable it, from the root of the repository:

```
python -m pip install pre-commit
python -m pre_commit install
```

The hook runs the first `python` on the PATH of the shell that commits, and that Python needs PyYAML. It comes
with [pre-commit](https://pre-commit.com), so run the two commands in that shell. A commit from a shell whose
`python` has no PyYAML is blocked with an import error.

## Status

Incubating. The specification 0.3 is frozen since 2026-12-26 ([review](spec/REVIEW-0.3.md)); the `workdef` command (`pip install -e .`) checks all 14 validation rules (`workdef validate <path>`) and the [agent bindings](#check-the-bindings) (`workdef check-bindings`); the [conformance corpus](conformance/README.md) has valid cases and a case for every rule and error code; importers and adapters are not built yet. Extracted from the work_framework research and mission-authoring practice of the AI-ROLEMASTER project, following the same path AgentDef took: research → separate repo → spec + conformance + tooling → adoption. See [ROADMAP.md](ROADMAP.md).

## License

TBD (intended: same open model as AgentDef).
