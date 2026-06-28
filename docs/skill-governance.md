# Skill Governance

Skill governance keeps reusable agent procedures maintainable.

A skill should be a durable workflow, not a dump of session history.

## What belongs in a skill

- When to use the workflow
- When not to use it
- Exact commands or tool sequences
- Inputs, outputs, and acceptance criteria
- Pitfalls learned from real failures
- Verification checklist

## What does not belong in a skill

- credentials
- one-off task status
- private memories
- long raw logs
- stale implementation history
- project-specific authority that belongs in project docs

## Audit checks

The starter skill audit checks for:

- invalid or missing `SKILL.md` frontmatter
- duplicate skill names
- missing `When to Use`, `Common Pitfalls`, or `Verification Checklist`
- oversized skill routers that should move details to references
- secret-looking strings

## Maintenance flow

1. Audit skills.
2. Create Kanban cards for material findings.
3. Patch the smallest safe surface.
4. Validate the skill again.
5. Review risky changes before adoption.

## Router/reference pattern

For large skills, keep `SKILL.md` as a concise router and move long recipes into `references/`. This keeps always-loaded context small while preserving detailed procedures when needed.
