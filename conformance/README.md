# Conformance

A corpus of valid and invalid packages for the validation rules of `spec/SPEC.md` §5. It is meant for any WorkDef validator. The format is the one of the AgentDef conformance corpus.

- `manifest.json` lists every case as `{kind, slug, rule, code, note}`. The directory of a case is `<kind>/<slug>`.
- `valid/` holds packages that MUST pass. Their `rule` and `code` are null.
- `invalid/` holds packages that MUST fail, named `ruleNN-<name>`. A validator MUST report `code`, the error of `rule`.

Every rule and every error code has at least one invalid case. Some have more, for the points that two readers of the specification could decide differently. The codes are those of Appendix A of `spec/SPEC.md`.

Each invalid case has one defect. A validator may report other errors that follow from it, and the case expects the code of the rule it is written for. This happens in `rule09-duplicated-campaign-context`: a nested mission is validated from its campaign, so the campaign also gives `invalid-mission` (rule 8). `rule08-listed-mission-with-a-cycle` is the other way round: the case is about rule 8, and the validator may also give `dependency-cycle` (rule 11).

Not in the corpus, because git does not carry it the same way everywhere: empty directories, symbolic links, names that differ only in case, and files that are not UTF-8. The tests of this validator cover them in `tests/`.

The driver for this validator is `tests/test_conformance.py`.
