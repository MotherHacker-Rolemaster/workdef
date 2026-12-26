# Spec Review — 0.3

Date: 2026-12-26 · Result: **frozen**, after five changes to the draft.

The question is the one of AgentDef's `spec/REVIEW.md`: does the section say what a validator MUST
check, or that the component is advisory? Every rule is also reviewed for two things: is it
unambiguous, and can it be tested.

## Changes made before freezing

| Where | Problem in the draft | Change |
|---|---|---|
| Rule 8 | It asked nested missions for rules 1-7 only: a campaign passed with a mission whose plan had a cycle and an undeclared role, while the same mission failed on its own | Every rule that applies to a mission: 1-7 and 9-14 |
| §5, last paragraph | It did not say whether rules 10-14 apply when `spec_version` is absent | They apply. AgentDef takes the opposite default (absent means oldest); here that would switch off five rules without a warning |
| Rule 5 | "All references" could include the `source:` of a binding, and a standalone mission using the example of §4.8 would then break the rule | References made from the manifest: the fields of rule 4 |
| §3.3 | Rules 5 and 9 depend on "nested", which was not defined | Definition added |
| Rule 8 | §4.4 puts missions under `missions/` and no rule checked it: a mission listed from another directory was not nested, and could carry its own `context/` | Every entry of `missions:` lies under `missions/` |

The version line and the title of §5 no longer say "draft".

## Components

- [x] `campaign.md`, `mission.md` — exist, not empty, Objective section (rule 1); other sections are advisory
- [x] `manifest.yaml` — required fields, types, `kind`, `spec_version` (rules 2, 3, 6, 7); unknown keys are not an error
- [x] `missions:` — each entry is a valid mission (rules 4, 5, 8)
- [x] `tasks:` — entry shape, dependencies, roles (rules 4, 5, 10, 11, 12)
- [x] `roles:` — a list (rule 6), matched by task roles (rule 12); the shape of an entry is not checked
- [x] `inputs:`, `outputs:` — lists (rule 6); free-form names
- [x] `tasks/` — listed files are not empty and have an Objective section (rule 13)
- [x] `plan.md` — not empty if present (rule 14); agreement with the manifest is normative, not checked
- [x] `variants/` — listed files exist (rule 4); content is advisory
- [x] `bindings/` — listed files exist (rule 4); validators MUST NOT require them to resolve (§4.8)
- [x] `context/`, `stakeholders/`, `sites/`, `reference/` — free content; not allowed in a nested mission (rule 9)
- [x] `framework/` — unconstrained by design (§4.9)
- [x] Context inheritance (§3.3) — containment (rule 5) and duplicate directories (rule 9); repeated text is not checked

Requirements that no validator checks, because a program cannot decide them: independence from an
agent or platform (§4.2, §4.6), a mission that keeps its meaning without bindings (§6), no execution logic in the plan and no contradiction with the
manifest (§4.3), campaign context provided to whoever executes (§3.3). References written in prose, and the
`source:` of a binding, are not checked either: rule 5 is about the manifest.

## Rules

"Unambiguous" is about the frozen text. "With I*n*" means that the text leaves a convention open and
the interpretation below settles it. The codes are those of Appendix A of `SPEC.md`. A code that exists in
AgentDef keeps its name and meaning.
The references to I8-I18 in the table were added after the freeze. I8 skips every rule that needs the manifest
and is cited for rules 1 and 2 only.

| Rule | Unambiguous | Testable | Error codes |
|---|---|---|---|
| 1 | with I1, I2, I8, I11, I14 | yes | `missing-mission-md`, `missing-campaign-md`, `missing-objective` |
| 2 | with I2, I8, I11, I14 | yes | `missing-manifest`, `invalid-yaml`, `missing-name` |
| 3 | with I3 | yes | `invalid-kind` |
| 4 | with I5, I9, I12 | yes | `missing-reference` |
| 5 | with I5, I9, I12, I13, I14 | yes | `reference-escapes-root` |
| 6 | with I3, I12, I16 | yes | `schema-violation` |
| 7 | with I3, I4 | yes | `unsupported-spec-version` |
| 8 | with I6, I10, I12, I14, I15 | yes | `invalid-mission` |
| 9 | with I13, I14 | yes | `duplicated-campaign-context` |
| 10 | with I2, I3, I12, I15 | yes | `invalid-task-entry` |
| 11 | with I5, I7, I15, I16 | yes | `unknown-dependency`, `dependency-cycle` |
| 12 | with I15, I16 | yes | `undeclared-role` |
| 13 | with I1, I2, I15, I17 | yes | `missing-task-objective` |
| 14 | with I2, I14, I15, I18 | yes | `empty-plan` |

## Interpretations

I1-I7 are of the review. I8-I10 were added on 2026-12-26, after the freeze, and I11-I18 on 2026-12-27, from
what the validator of this repository does. They change no rule text.

- **I1. Headings.** The Objective section is a level-1 or level-2 heading (`#` or `##`) whose text is exactly
  `Objective`, in any case, outside code fences.
- **I2. Empty.** A file with only white space is empty; so is a string.
- **I3. Null.** A key present with no value is not absent: it fails the check of its type.
- **I4. Versions.** `spec_version: 0.3` without quotes is read as `"0.3"`. An unknown version gives the
  error of rule 7 and rules 10-14 are not run.
- **I5. Paths.** Relative to the manifest, with `/`. Two paths are compared after normalising
  (`./a` is `a`) and case-sensitively, also on systems that are not. The `..` test of rule 5 looks at
  the path as written. Symbolic links are resolved before checking
  containment. A drive letter or a leading `/` is absolute. A directory does not satisfy
  rule 4 for `tasks`, `bindings` and `variants`; an entry of `missions` is a directory.
- **I6. Missions.** "Under `missions/`" is at any depth, after normalising the path. An entry of `missions:` that declares `kind: campaign` fails rule 8. A directory
  under `missions/` that is not listed is not validated.
- **I7. Repeated tasks.** A path listed twice is not an error in 0.3; its dependencies are added up.
- **I8. Unreadable input.** If the manifest cannot be read, only rule 2 reports it: the rules that need it are
  skipped, and rule 1 accepts `campaign.md` or `mission.md`. A file that is not UTF-8 gives a coded error
  (`invalid-yaml`, or `missing-objective` for the root file), never a traceback; a BOM is accepted.
- **I9. Malformed references.** An entry of `bindings`, `variants` or `missions` that is not a non-empty string
  gives `missing-reference`. A backslash is not a separator on any system: `tasks\a.md` gives
  `missing-reference`. `C:/x`, `C:x`, `//host/x` and `/x` give `reference-escapes-root` on any system. A
  reference that breaks rule 5 is not looked up on disk by rule 4.
- **I10. Errors of a listed mission.** Rule 8 gives one `invalid-mission` per failing mission, plus the errors
  found inside it with their own codes and the path of the mission in the message.
- **I11. Manifest that is not a mapping.** A manifest that parses but is empty or not a mapping counts as one that
  cannot be read (I8): `invalid-yaml`, rule 2. With no readable manifest and neither root file, rule 1 gives
  `missing-mission-md`.
- **I12. Entries that name nothing.** A `missions` entry that is not a non-empty string names no mission:
  `missing-reference` only, no `invalid-mission`. A `tasks` entry with no non-empty string path, as the
  entry itself or as its `path`, is not a reference: rules 4 and 5 ignore it and rule 10 reports it, so in a
  `"0.1"` or `"0.2"` package no rule does. An entry with a good path and another key wrong is still a reference.
  A list field that is not a list is reported by rule 6 only, except `roles` (I16).
- **I13. Nesting.** "Nested" (§3.3) is decided from the real location of the directory, and the package root of a
  nested mission is that of the outermost campaign. A `..` reference of a nested mission that leaves that campaign
  and enters it again by its exact name is inside: containment looks at where the path ends.
- **I14. Names.** The case-sensitive comparison of I5 also holds for the names of the root files, `manifest.yaml`,
  `plan.md`, `missions/` and the directories of rule 9.
- **I15. Rules 10-14.** They run on a campaign too, if the content is there. Each manifest is looked at with its
  own `spec_version`, also that of a listed mission. With an unreadable manifest they do not run. Rules 11-13
  ignore an entry with no path and any key that rule 10 rejects; the rest of the entry is still checked.
- **I16. Dependencies and roles.** Rule 11 reports one cycle for each manifest, also if there are more. Rule 12
  takes the names of the `roles` entries that are mappings with a string `name`. If `roles` is not a list, a task
  role gives `undeclared-role` besides the `schema-violation` of rule 6.
- **I17. Task files.** A task file that is not UTF-8 gives `missing-task-objective`; a BOM is accepted. A file that
  rule 4 or 5 reports is not read by rule 13, and for one listed twice rule 13 gives one error.
- **I18. The plan file.** `plan.md` is an exception to I8: one that is not UTF-8 gives no error, it is not empty.
  One with only a BOM is empty. One that cannot be opened gives `empty-plan`. A directory with that name is not
  the file.

One defect may break several rules: a missing mission breaks 4 and 8, and any defect of a listed
mission also breaks rule 8 of its campaign. A validator may report all of them; a conformance case expects the code of the rule it is written for.

## For a later version

The content of binding files; the shape of `roles:` entries (one without `name`, repeated names);
repeated task paths; a rule for "under `tasks/`" (§4.4), stated but not checked; warnings for task and
mission files that nobody lists; a way to check references written in prose; the manifest references
into campaign context that §4.5 mentions, for which there is no dedicated field.

## Evidence

A throwaway validator, written from the text of §5 and not kept in this repository, was run on
2026-12-26 with the frozen text and interpretations I1-I7:

- 7 of 7 packages pass: the example campaign and its mission, the two templates,
  `conformance/valid/minimal`, and one more campaign with its mission from outside this repository.
- 14 invalid packages, one per rule: each fails the rule it was written for. The one for rule 9 also
  fails rule 8, as said above.
- The campaign that passed under the draft with a cycle and an undeclared role in its mission now
  fails rule 8, and so does a campaign that lists `other/m`.

Not tested: Windows (case, `\`, drive letters), symbolic links, and files that are not UTF-8. They
belong to the tests of the real validator.
