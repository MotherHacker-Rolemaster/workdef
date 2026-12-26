# Changelog

## Unreleased

- Validator: package `pysrc/workdef`, command `workdef validate <path>`, with rules 1-9 of `spec/SPEC.md`
  §5. Rules 10-14 are not implemented yet, so it says which rules it checked and never reports a PASS.
  Needs PyYAML.
- Interpretations I8-I10 (unreadable input, malformed references, errors of a listed mission) added to
  [`spec/REVIEW-0.3.md`](spec/REVIEW-0.3.md).
- **spec 0.3 frozen** (2026-12-26). No rule text of 0.3 changes from here on; a rule change goes to a
  new `spec_version`. The appendix of error codes is still to be added and changes no rule. Review:
  [`spec/REVIEW-0.3.md`](spec/REVIEW-0.3.md).
- Changes made to the 0.3 draft by the review, before freezing:
  - Rule 8: a campaign's missions must satisfy every rule that applies to a mission (1-7 and 9-14),
    not only 1-7; and every entry of `missions:` lies under `missions/`.
  - Rules 10-14 also apply to a manifest with no `spec_version`.
  - Rule 5 covers the references made from the manifest (the fields of rule 4).
  - §3.3 defines when a mission is *nested*.
