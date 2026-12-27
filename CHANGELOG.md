# Changelog

## Unreleased

- Conformance corpus: nine more cases, for what the review of 0.3 changed or settled (rules 9-14 on listed
  missions, no `spec_version`, `..` inside the package, code fences and others).
- The test suite runs on Python 3.10: one test file used an f-string that only 3.12 reads.
- `.pre-commit-config.yaml`: one hook that runs `python tools/scorecard.py --check` on `git commit`, not on the
  commit that `git merge` makes by itself. See the README to enable it.
- `tools/scorecard.py` validates every package under `examples/` and `templates/` and writes
  [`docs/scorecard.md`](docs/scorecard.md); `--check` fails on a failing package or a stale file.
- Command `workdef check-bindings <path> --map <file>`: checks that the `agentdef:` bindings of a mission or a
  campaign resolve to a valid agent. It needs `agentdef` installed; `workdef validate` does not. See the README.
- The worked mission binding has no `source:` key.
- Validator: package `pysrc/workdef`, command `workdef validate <path>`, with the 14 rules of `spec/SPEC.md`
  §5. Rules 10-14 apply from `spec_version` `"0.3"`, and to a manifest with no `spec_version`. Needs PyYAML.
- Conformance corpus in [`conformance/`](conformance/README.md), indexed by `manifest.json`: valid packages,
  and at least one invalid package for every rule and error code. Driver: `tests/test_conformance.py`.
- Appendix A of `spec/SPEC.md`: the error codes, each with its rule and meaning. `tests/test_error_codes.py`
  keeps its codes and rule numbers equal to those of `rules.py`.
- Interpretations I8-I10 (unreadable input, malformed references, errors of a listed mission) added to
  [`spec/REVIEW-0.3.md`](spec/REVIEW-0.3.md).
- Interpretations I11-I18 added to the same file: what the validator already does and I1-I10 did not say.
- **spec 0.3 frozen** (2026-12-26). No rule text of 0.3 changes from here on; a rule change goes to a
  new `spec_version`. The error codes are in Appendix A, added after the freeze; it changes no
  rule. Review: [`spec/REVIEW-0.3.md`](spec/REVIEW-0.3.md).
- Changes made to the 0.3 draft by the review, before freezing:
  - Rule 8: a campaign's missions must satisfy every rule that applies to a mission (1-7 and 9-14),
    not only 1-7; and every entry of `missions:` lies under `missions/`.
  - Rules 10-14 also apply to a manifest with no `spec_version`.
  - Rule 5 covers the references made from the manifest (the fields of rule 4).
  - §3.3 defines when a mission is *nested*.
