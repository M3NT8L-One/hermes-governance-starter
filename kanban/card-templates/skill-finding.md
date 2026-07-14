# Skill Governance Exception

Use this card only for durable multi-step remediation or a human decision. A clean steward review needs no card.

## Event / finding

- Source evidence:
- Skill path or generic handle:
- Steward digest:
- Finding type:
- Severity / risk:
- Provenance: local | bundled/upstream | generated | unknown

## Proposed outcome

- Ack status: clean | applied | superseded
- Base revision, if mutating:
- Expected result revision:
- Reviewer required:

## Acceptance criteria

- [ ] Exact current digest/revision was loaded before review.
- [ ] Skill still has valid frontmatter and references.
- [ ] Procedure belongs in a skill, not memory/docs/report.
- [ ] `When to Use`, pitfalls, and verification are present when applicable.
- [ ] Bundled/upstream, generated, and unknown-provenance source was not mutated locally.
- [ ] No credentials, private facts, paths, routes, IDs, or raw source bodies were added to evidence.
- [ ] Targeted tests and skill audit pass.
- [ ] Independent reviewer signs off if behavior changed materially.
- [ ] Steward acknowledgment is bound to the exact reviewed digest.

## Evidence

Attach concise relative-path receipts, validation summaries, and reviewer verdicts. Do not paste full skill bodies or private runtime payloads.
