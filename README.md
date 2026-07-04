# WorkDef

**Define the work, not the worker.**

Every AI platform now has a way to define agents — and [AgentDef](https://agentdef.github.io/agentdef/) unifies them. But the *work given to agents* is still defined ad hoc: prompt briefs, tickets, SOP docs, one-off "mission" files. WorkDef is an open specification that captures a unit of demanded work — objective, context, deliverable, constraints, acceptance criteria — in one canonical, human-readable directory, agnostic of which agent (or human) executes it.

WorkDef is the demand-side companion to AgentDef:

```
WorkDef  (what is asked)   ──binding──▶   AgentDef  (what the agent is)
```

## Ontology

- **Campaign** — a bounded period or objective grouping missions
- **Mission** — a self-contained unit of work with a deliverable (the package unit)
- **Task** — the smallest meaningful unit of work inside a mission
- **Role** — the slot a mission declares, which a binding maps to a concrete agent

## Quick start

The smallest valid mission:

```
my-mission/
├── mission.md        # What is demanded (Objective required)
└── manifest.yaml     # name: my-mission
```

Copy [`templates/starter`](templates/starter) and fill it in. See [`spec/SPEC.md`](spec/SPEC.md) for the full specification (v0.1 draft) and [`examples/`](examples/) for a worked real-world mission bound to an AgentDef agent.

## Status

Early draft, incubating. Extracted from the work_framework research and mission-authoring practice of the AI-ROLEMASTER project, following the same path AgentDef took: research → separate repo → spec + conformance + tooling → adoption. See [ROADMAP.md](ROADMAP.md).

## License

TBD (intended: same open model as AgentDef).
