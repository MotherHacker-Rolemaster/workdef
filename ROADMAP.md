# WorkDef Roadmap

Mirrors the maturation path that took UADF research to the published AgentDef spec.

## Phase 0 — Incubation (current)

- [x] Ontology decision: Campaign / Mission / Task canonical; Roles→bindings
- [x] SPEC.md v0.1 draft: package layout, canonical components, validation rules
- [x] SPEC.md v0.2: campaign as context container (adventure-module model — world before missions), context inheritance, anti-duplication rule
- [x] SPEC.md v0.3: plan of action — enriched manifest `tasks:` (depends_on/role/milestone, source of truth) + optional `plan.md` narrative; canonical task sections (`## Objective` required); validation rules 10-14
- [x] Starter templates (mission + campaign)
- [x] First real example (weekly-twitter-links-report, bound to AgentDef twitter-news-analyst)
- [x] Campaign-level worked example (partner-intelligence-campaign: context/, stakeholders/, sites/, reference/ + nested mission)
- [ ] Model 2-3 more real missions from AI-ROLEMASTER to pressure-test the shape
- [ ] Rolemaster framework/ example (XP, difficulty ratings, campaign cadence in game terms)

## Phase 1 — Validation

- [ ] `workdef validate` CLI (Python, same stack as agentdef)
- [ ] Error codes appendix
- [ ] Conformance corpus (valid/ + invalid/ per rule, manifest.json)
- [ ] Pre-commit hook

## Phase 2 — Interop

- [ ] Binding resolution contract (agentdef:, human:, service: schemes)
- [ ] Importers: markdown briefs, ticket exports (Jira/Linear), SOP docs
- [ ] Adapters: render a mission as a platform-specific brief (Claude, Copilot, CrewAI task)
- [ ] Round-trip fixed point (import → canonical → adapt)

## Phase 3 — Publication & adoption

- [ ] Docs site + scorecard (as agentdef.github.io)
- [ ] Publish to PyPI
- [ ] Adopt back into AI-ROLEMASTER: work_framework → external WorkDef dependency (same move as agent_framework → AgentDef, July 2026)
