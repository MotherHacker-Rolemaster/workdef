# WorkDef

## A framework-agnostic specification for defining work given to AI agents

Version: 0.1.0 — July 2026 (Draft)

Spec versions are independent of tooling versions.

---

# 1. Introduction

Every team that deploys AI agents reinvents the same artifacts: prompt briefs, ticket templates, SOP documents, "mission" files, workflow YAML. The concepts are always the same — an objective, a context, a deliverable, constraints, acceptance criteria — but the files differ per team and per platform.

[AgentDef](https://agentdef.github.io/agentdef/) standardized the *supply side*: what an agent IS. WorkDef standardizes the *demand side*: what is ASKED of agents. A WorkDef package captures a unit of work — its objective, context, deliverable, constraints, and acceptance criteria — in one canonical, human-readable directory of markdown and YAML, made to live in git.

WorkDef is deliberately agent-agnostic: a well-formed mission can be handed to any agent (or human) that satisfies its role requirements. The connection between a mission and a specific agent is an explicit, optional **binding**.

# 2. Ontology

WorkDef defines three levels:

| Level | Definition | Analogy (org design) |
|---|---|---|
| **Campaign** | A bounded period or objective grouping missions | Project |
| **Mission** | A self-contained unit of demanded work with a deliverable | Process |
| **Task** | The smallest meaningful unit of work inside a mission | Task |

A fourth concept, **Role**, is the joint between WorkDef and agent definitions: a mission declares the roles it requires; bindings map roles to concrete agents (e.g. AgentDef packages).

Lineage note: this ontology canonicalizes the Campaign/Mission/Task vocabulary (from AI-ROLEMASTER) and maps the earlier Roles/Tasks/Processes/Projects work-definition ontology onto it: Project → Campaign, Process → Mission, Task → Task, Role → role declaration + binding.

# 3. Package layout

The package unit is the **mission directory**:

```
my-mission/
├── mission.md        # REQUIRED — what is demanded
├── manifest.yaml     # REQUIRED — name and composition
├── tasks/            # optional — atomic units of work
├── variants/         # optional — context-specific customizations (deltas)
├── bindings/         # optional — role → agent mappings
└── framework/        # optional — unconstrained framework-specific content
```

A **campaign directory** groups missions:

```
my-campaign/
├── campaign.md       # REQUIRED — objective and scope of the campaign
├── manifest.yaml     # REQUIRED — name, kind: campaign, missions list
└── missions/         # mission directories (or manifest references to them)
```

# 4. Canonical components

## 4.1 `mission.md` (required)

Human-readable definition of the demanded work. Canonical H2 sections:

| Section | Required | Content |
|---|---|---|
| `## Objective` | **yes** | What must be achieved, in 1-3 sentences |
| `## Context` | no | Who it is for, when it applies, required inputs |
| `## Deliverable` | no | What must be handed over, and its expected format |
| `## Constraints` | no | What must NOT be done; what must be confirmed before proceeding |
| `## Acceptance Criteria` | no | Observable conditions under which the mission is well resolved |
| `## Examples` | no | Example inputs and good outputs |

Unknown sections are allowed and preserved. The mission definition MUST NOT depend on a specific agent, model, or platform.

## 4.2 `manifest.yaml` (required)

```yaml
name: my-mission            # REQUIRED — machine name
description: One-liner      # optional
spec_version: "0.1"         # optional but recommended
kind: mission               # optional; mission (default) | campaign

tasks:                      # optional — ordered decomposition
  - tasks/collect.md
  - tasks/report.md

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

## 4.3 `tasks/` (optional)

One markdown file per task. Recommended sections: `## Inputs`, `## Steps`, `## Outputs`. Tasks are ordered by their position in the manifest `tasks:` list. A task SHOULD be small enough to be individually automatable.

## 4.4 `variants/` (optional)

A variant is a delta, not a copy: it states only what changes relative to the base mission (objective shifts, output format, constraints) for a specific client, project, or context. Markdown, free structure, but SHOULD begin by naming the base mission.

## 4.5 `bindings/` (optional)

YAML files mapping declared roles to concrete executors:

```yaml
role: analyst
agent: agentdef:twitter-news-analyst    # scheme:name reference
source: ../agents/twitter-news-analyst  # optional locator (path or URL)
```

The `agentdef:` scheme references an AgentDef package by manifest name. Other schemes (`human:`, `service:`) are permitted; validators MUST NOT require bindings to resolve — bindings are declarations, and resolution is a runtime concern.

## 4.6 `framework/` (optional)

Unconstrained by this spec. Framework-specific mechanics (e.g. Rolemaster XP, difficulty ratings, campaign cadence) live here.

# 5. Validation rules (draft)

1. `mission.md` (or `campaign.md` for `kind: campaign`) exists, is non-empty, and contains an H2 `## Objective` section (H1 fallback permitted).
2. `manifest.yaml` exists, parses as YAML, is a mapping, and has a non-empty string `name`.
3. `kind`, if present, is `mission` or `campaign`.
4. Every file referenced from the manifest (`tasks`, `bindings`, `variants`) exists.
5. All manifest references are relative paths contained within the package directory (no absolute paths, no `..` escapes).
6. Manifest fields have the declared types (`name`/`description` strings; `tasks`/`roles`/`bindings`/`variants`/`inputs`/`outputs` lists).
7. `spec_version`, if present, is a known version (`"0.1"`).
8. For campaigns: every entry in `missions:` resolves to a directory that itself satisfies rules 1-7 with `kind: mission`.

Error codes, a conformance corpus, and importer/adapter contracts are planned — see ROADMAP.

# 6. Relationship to AgentDef

| Question | Standard |
|---|---|
| What IS the agent? (identity, instructions, skills, tools) | AgentDef |
| What is ASKED of it? (objective, deliverable, acceptance) | WorkDef |
| How does the agent internally work? (`workflows/` in AgentDef) | AgentDef |
| Who executes this mission? (`bindings/` in WorkDef) | WorkDef |

Design invariants:

- A WorkDef mission MUST remain meaningful with all bindings removed.
- An AgentDef agent MUST remain valid with no missions assigned.
- The same mission MAY be bound to different agents in different deployments; the same agent MAY serve many missions.

# 7. Design principles

1. **Markdown-first, git-native** — plain files a human can read in one pass.
2. **Demand is not supply** — no agent internals in a mission definition.
3. **Deltas over copies** — variants state only differences.
4. **Declarations over resolution** — validators check shape, never execute work or resolve bindings.
5. **Progressive formality** — the smallest valid mission is two files; structure grows only when the work demands it.
