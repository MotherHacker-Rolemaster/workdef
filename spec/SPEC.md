# WorkDef

## A framework-agnostic specification for defining work given to AI agents

Version: 0.3.0 — frozen 2026-12-26

Spec versions are independent of tooling versions.

---

# 1. Introduction

Every team that deploys AI agents reinvents the same artifacts: prompt briefs, ticket templates, SOP documents, "mission" files, workflow YAML. The concepts are always the same — an objective, a context, a deliverable, constraints, acceptance criteria — but the files differ per team and per platform.

[AgentDef](https://agentdef.github.io/agentdef/) standardized the *supply side*: what an agent IS. WorkDef standardizes the *demand side*: what is ASKED of agents. A WorkDef package captures work in canonical, human-readable directories of markdown and YAML, made to live in git.

WorkDef is deliberately agent-agnostic: a well-formed mission can be handed to any agent (or human) that satisfies its role requirements. The connection between a mission and a specific agent is an explicit, optional **binding**.

# 2. Ontology

WorkDef defines three levels:

| Level | Definition | Real-world analogy |
|---|---|---|
| **Campaign** | A shared world of context — a client, account, or large program — within which missions happen | Client dossier / program |
| **Mission** | A self-contained unit of demanded work with a deliverable | Engagement / project |
| **Task** | The smallest meaningful unit of work inside a mission | Work item |

A fourth concept, **Role**, is the joint between WorkDef and agent definitions: a mission declares the roles it requires; bindings map roles to concrete agents (e.g. AgentDef packages).

A fifth concept, the **Plan**, is the ordered arrangement of a mission's tasks: dependencies, role assignments, and milestones. The plan is *demand-side sequencing* — "this must happen in this order" — never execution logic, which belongs to whoever executes (see §4.3).

**A campaign is a context container, not a folder of missions.** The design mirrors the structure of tabletop adventure modules, where suggested adventures are one late chapter and everything before them — the land, politics and power, notable characters, sites of interest, reference tables — is the world those adventures assume. Likewise, a client can commission many missions; none of them re-explains who the client is.

Lineage: this ontology canonicalizes the Campaign/Mission/Task vocabulary of the AI-ROLEMASTER project and maps the earlier work-definition ontology onto it (Project → Campaign, Process → Mission, Task → Task, Role → role declaration + binding).

## 2.1 RPG equivalence

WorkDef component names are register-neutral; this table records the adventure-module language they descend from:

| Adventure module | WorkDef | Real-world content |
|---|---|---|
| The Land (climate, flora, fauna) | `context/environment.md` | Market, sector, technology landscape |
| Politics and Power | `context/politics.md` | Org structure, sponsors, internal dynamics |
| Culture and Social Structure | `context/culture.md` | Vocabulary, conventions, ways of working |
| A Brief Timeline / History | `context/timeline.md` | Account history, prior engagements |
| NPCs | `stakeholders/` | Stakeholder and contact profiles |
| Sites of Interest (layouts, maps) | `sites/` | Systems, environments, locations |
| Master Tables | `reference/` | Shared reference data |
| Suggested Adventures | `missions/` | The commissioned work |
| Adventure outline (acts and scenes) | `plan.md` + manifest `tasks:` | Ordered plan of action |
| The Task: Aids / Obstacles / Rewards | mission `## Resources` / `## Risks` / `## Rewards` | Available help / known difficulties / expected return |

# 3. Package layout

## 3.1 Campaign directory

The campaign is the primary context unit:

```
my-campaign/
├── campaign.md          # REQUIRED — overview: what this world is, why it exists
├── manifest.yaml        # REQUIRED — name, kind: campaign, composition
├── context/             # optional — the setting missions assume
│   ├── environment.md   #   surroundings: market, sector, tech landscape
│   ├── politics.md      #   power structure and dynamics
│   ├── culture.md       #   vocabulary, conventions, ways of working
│   └── timeline.md      #   history and key events
├── stakeholders/        # optional — one file per notable person/party
├── sites/               # optional — systems, environments, locations
├── reference/           # optional — shared reference data (tables, datasets)
├── missions/            # optional — mission directories (inherit all the above)
└── framework/           # optional — unconstrained framework-specific content
```

All context components are free-form markdown; the filenames under `context/` above are RECOMMENDED, not required.

## 3.2 Mission directory

Missions are valid standalone or nested under a campaign's `missions/`:

```
my-mission/
├── mission.md        # REQUIRED — what is demanded
├── manifest.yaml     # REQUIRED — name and composition (incl. the task plan)
├── plan.md           # optional — human narrative of the plan of action
├── tasks/            # optional — atomic units of work
├── variants/         # optional — context-specific customizations (deltas)
├── bindings/         # optional — role → agent mappings
└── framework/        # optional — unconstrained framework-specific content
```

## 3.3 Context inheritance

A mission nested inside a campaign **implicitly inherits the campaign's entire context** — `campaign.md`, `context/`, `stakeholders/`, `sites/`, `reference/`. Missions MUST NOT duplicate campaign context; they state only what is mission-specific.

A mission is **nested** when it lies inside the `missions/` directory of a campaign, that is, of a directory whose manifest declares `kind: campaign`. This holds also when the mission is validated from its own directory.

Consequences:

- A nested mission MAY reference campaign files with upward relative paths (e.g. `../../stakeholders/cto.md`); references MUST stay within the outermost package root.
- A standalone mission remains fully valid; it simply carries its own context in `mission.md`.
- Consumers preparing a nested mission for execution MUST provide the campaign context alongside the mission definition.

# 4. Canonical components

## 4.1 `campaign.md` (required for campaigns)

Canonical H2 sections:

| Section | Required | Content |
|---|---|---|
| `## Objective` | **yes** | Why this campaign exists; the overarching goal |
| `## Overview` | no | What this world/client/program is |
| `## Scope` | no | Boundaries: what belongs to this campaign and what does not |
| `## Timeline` | no | Bounded period, phases, key dates |

## 4.2 `mission.md` (required for missions)

Canonical H2 sections:

| Section | Required | Content |
|---|---|---|
| `## Objective` | **yes** | What must be achieved, in 1-3 sentences |
| `## Context` | no | Mission-specific context only (campaign context is inherited) |
| `## Deliverable` | no | What must be handed over, and its expected format |
| `## Constraints` | no | What must NOT be done; what must be confirmed before proceeding |
| `## Resources` | no | Aids available: access, documents, contacts, budget, prior work |
| `## Risks` | no | Known obstacles and how to treat them |
| `## Rewards` | no | Expected return: success outcomes, compensation, follow-on work |
| `## Acceptance Criteria` | no | Observable conditions under which the mission is well resolved |
| `## Examples` | no | Example inputs and good outputs |

Unknown sections are allowed and preserved. The mission definition MUST NOT depend on a specific agent, model, or platform.

## 4.3 The plan of action

A mission's plan has two representations with distinct duties:

1. **The manifest `tasks:` list is the source of truth** — the structured, machine-readable plan: order, dependencies, role assignments, milestones (see §4.4).
2. **`plan.md` is the optional human narrative** — phases, sequencing rationale, checkpoints, in prose. It MUST NOT contradict the manifest; where they diverge, the manifest governs. `plan.md` is identified by filename convention (like `mission.md`) and needs no manifest entry.

The plan is **declarative, not orchestration**: it states what must precede what, who (which role) does each part, and which points mark reviewable progress. It MUST NOT contain execution logic — conditions, loops, retries, error handling — which is the executor's concern (an agent's own `workflows/` in AgentDef terms). This preserves the demand/supply boundary of §6 and design principle 5.

`plan.md` has no required sections. Recommended shape: open by naming the base mission, then describe phases in order, noting for each the tasks involved, the role responsible, and the milestone (if any) that closes it.

## 4.4 `manifest.yaml` (required)

Campaign form:

```yaml
name: my-campaign
description: One-liner
spec_version: "0.3"
kind: campaign

missions:                   # optional — directories under missions/
  - missions/first-engagement
```

Mission form:

```yaml
name: my-mission
description: One-liner
spec_version: "0.3"
kind: mission               # default when omitted

tasks:                      # optional — the ordered plan (see below)
  - tasks/collect.md                      # short form: just the path
  - path: tasks/analyze.md                # object form: plan attributes
    depends_on: [tasks/collect.md]
    role: analyst
  - path: tasks/report.md
    depends_on: [tasks/analyze.md]
    role: analyst
    milestone: true

roles:                      # optional — demand-side role declarations
  - name: analyst
    description: Reads sources and produces the report

bindings:                   # optional — file references into bindings/
  - bindings/default.yaml

variants:                   # optional — file references into variants/
  - variants/executive.md

inputs:                     # optional — free-form input type names
  - link_list
outputs:
  - markdown_report
```

Each `tasks:` entry is either a **string** (a task file path — the pre-0.3 form, still valid) or a **mapping** with:

| Key | Required | Type | Meaning |
|---|---|---|---|
| `path` | **yes** | string | Task file, under `tasks/` |
| `depends_on` | no | list of strings | Task paths (declared in this same list) that must complete first |
| `role` | no | string | A role `name` declared under `roles:` |
| `milestone` | no | boolean | Marks a reviewable checkpoint when this task completes |

List position remains the default ordering; `depends_on` declares hard prerequisites on top of it. Tasks with no dependency between them MAY be done in any order or in parallel — the spec does not decide this; the executor does.

## 4.5 `context/`, `stakeholders/`, `sites/`, `reference/` (campaign, optional)

Free-form markdown (and data files under `reference/`). One file per stakeholder and per site is RECOMMENDED. These components carry the world that nested missions assume; validators check existence of manifest references into them, never content.

## 4.6 `tasks/` (mission, optional)

One markdown file per task, referenced from the manifest `tasks:` list. Canonical H2 sections, mirroring the `mission.md` contract:

| Section | Required | Content |
|---|---|---|
| `## Objective` | **yes** | What this task accomplishes, in 1-2 sentences |
| `## Inputs` | no | What the task needs to start (including outputs of prerequisite tasks) |
| `## Steps` | no | Suggested procedure, as an ordered list |
| `## Outputs` | no | What the task produces, and for whom (often the next task) |
| `## Acceptance Criteria` | no | Observable conditions under which the task is done |

Unknown sections are allowed and preserved. A task SHOULD be small enough to be individually automatable, and — like the mission — MUST NOT depend on a specific agent, model, or platform. Sequencing data (order, dependencies, role) lives in the manifest, not in the task file.

## 4.7 `variants/` (mission, optional)

A variant is a delta, not a copy: it states only what changes relative to the base mission for a specific context. Markdown, free structure, but SHOULD begin by naming the base mission.

## 4.8 `bindings/` (mission, optional)

YAML files mapping declared roles to concrete executors:

```yaml
role: analyst
agent: agentdef:twitter-news-analyst    # scheme:name reference
source: ../agents/twitter-news-analyst  # optional locator (path or URL)
```

The `agentdef:` scheme references an AgentDef package by manifest name. Other schemes (`human:`, `service:`) are permitted. Validators MUST NOT require bindings to resolve — bindings are declarations; resolution is a runtime concern.

## 4.9 `framework/` (optional, both levels)

Unconstrained by this spec. Framework-specific mechanics (e.g. Rolemaster XP, difficulty ratings, campaign cadence, encounter tables in game terms) live here.

# 5. Validation rules

1. The root definition file exists, is non-empty, and contains an H2 `## Objective` section (H1 fallback permitted): `campaign.md` for `kind: campaign`, `mission.md` otherwise.
2. `manifest.yaml` exists, parses as YAML, is a mapping, and has a non-empty string `name`.
3. `kind`, if present, is `mission` or `campaign`.
4. Every file referenced from the manifest (`tasks` — string form or object `path` — `bindings`, `variants`, `missions`) exists.
5. All references made from the manifest (the fields of rule 4) resolve within the **outermost package root**: no absolute paths; upward paths (`..`) are permitted only for a nested mission referencing its enclosing campaign, and MUST NOT escape the campaign root. For standalone packages, no `..` at all.
6. Manifest fields have the declared types (`name`/`description` strings; `tasks`/`roles`/`bindings`/`variants`/`missions`/`inputs`/`outputs` lists).
7. `spec_version`, if present, is a known version (`"0.1"`, `"0.2"`, `"0.3"`).
8. For campaigns: every entry in `missions:` lies under `missions/` and resolves to a directory that itself satisfies, as a mission, every rule that applies to it (1-7 and 9-14).
9. A nested mission MUST NOT contain `context/`, `stakeholders/`, `sites/`, or `reference/` directories — that content belongs to the campaign (anti-duplication rule).
10. Each `tasks:` entry is a string or a mapping with a non-empty string `path`; `depends_on`, if present, is a list of strings; `role`, if present, is a string; `milestone`, if present, is a boolean.
11. Every `depends_on` entry references a task path declared in the same `tasks:` list, and the dependency graph is acyclic.
12. Every task `role` matches a role `name` declared under `roles:` in the same manifest.
13. Every task file referenced from the manifest is non-empty and contains an H2 `## Objective` section (H1 fallback permitted).
14. `plan.md`, if present, is non-empty. Validators check nothing further — consistency between `plan.md` and the manifest is normative (§4.3) but not machine-checked.

Rules 10-14 apply from `spec_version` `"0.3"`; packages declaring `"0.1"`/`"0.2"` are validated without them. A manifest with no `spec_version` is validated with them. Error codes are in Appendix A, the conformance corpus is in `conformance/`, and importer/adapter contracts are planned — see ROADMAP.

# 6. Relationship to AgentDef

| Question | Standard |
|---|---|
| What IS the agent? (identity, instructions, skills, tools) | AgentDef |
| What is ASKED of it? (objective, deliverable, acceptance) | WorkDef |
| What world does the work happen in? (client, politics, systems) | WorkDef campaign |
| In what order must the demanded work proceed? (plan, dependencies, milestones) | WorkDef |
| How does the agent internally work? (`workflows/` in AgentDef) | AgentDef |
| Who executes this mission? (`bindings/` in WorkDef) | WorkDef |

Design invariants:

- A WorkDef mission MUST remain meaningful with all bindings removed.
- An AgentDef agent MUST remain valid with no missions assigned.
- The same mission MAY be bound to different agents in different deployments; the same agent MAY serve many missions.
- Campaign context describes the world, never the executor: agent knowledge belongs in AgentDef `knowledge/`, world knowledge in WorkDef `context/`.
- The WorkDef plan declares demanded sequencing; how an executor traverses it (parallelism, retries, tooling) is the executor's own workflow.

# 7. Design principles

1. **Markdown-first, git-native** — plain files a human can read in one pass.
2. **The world outlives the work** — campaign context is written once and inherited by every mission; missions state only what is theirs.
3. **Demand is not supply** — no agent internals in a work definition.
4. **Deltas over copies** — variants state only differences.
5. **Declarations over resolution** — validators check shape, never execute work or resolve bindings; plans declare order, never orchestrate execution.
6. **Progressive formality** — the smallest valid mission is two files; a campaign grows sections only as its world demands.

# Appendix A - Error codes

| Code | Rule | Meaning |
|---|---|---|
| `missing-mission-md` | 1 | `mission.md` does not exist in a package that is not `kind: campaign` |
| `missing-campaign-md` | 1 | `campaign.md` does not exist in a package of `kind: campaign` |
| `missing-objective` | 1 | The root definition file has no Objective section in readable text |
| `missing-manifest` | 2 | `manifest.yaml` does not exist |
| `invalid-yaml` | 2 | `manifest.yaml` cannot be read as YAML, or is not a mapping |
| `missing-name` | 2 | The manifest has no non-empty string `name` |
| `invalid-kind` | 3 | `kind` is not `mission` or `campaign` |
| `missing-reference` | 4 | A reference of the manifest names no existing file (directory, for `missions`), or an entry of `bindings`, `variants` or `missions` is not a non-empty string |
| `reference-escapes-root` | 5 | A reference of the manifest is absolute, uses `..` where it is not permitted, or leaves the outermost package root |
| `schema-violation` | 6 | A manifest field does not have its declared type |
| `unsupported-spec-version` | 7 | `spec_version` is not a known version |
| `invalid-mission` | 8 | A non-empty string in `missions:` of a campaign names no directory under `missions/`, names a campaign, or names a mission that is not valid |
| `duplicated-campaign-context` | 9 | A nested mission contains `context/`, `stakeholders/`, `sites/` or `reference/` |
| `invalid-task-entry` | 10 | A `tasks:` entry, or one of its keys, does not have the declared shape |
| `unknown-dependency` | 11 | `depends_on` names a task path that `tasks:` does not declare |
| `dependency-cycle` | 11 | The task dependencies form a cycle |
| `undeclared-role` | 12 | A task `role` matches no role `name` under `roles:` |
| `missing-task-objective` | 13 | A listed task file has no Objective section in readable text |
| `empty-plan` | 14 | `plan.md` is empty, or cannot be opened |
