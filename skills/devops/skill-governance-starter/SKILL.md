---
name: skill-governance-starter
description: Use when maintaining generic Hermes skill governance: validating SKILL.md files, reducing duplicate or bloated workflows, routing long details to references, and reviewer-gating behavior-changing procedure edits.
version: 1.0.0
author: Hermes Governance Starter
license: MIT
metadata:
  hermes:
    tags: [skills, governance, validation, maintenance]
    related_skills: [memory-governance-starter, kanban-governance-starter]
    lifecycle: starter
    risk_level: repo_mutation_gated
    approval_required_for: [source_skill_mutation, destructive_cleanup, credential_changes]
---

# Skill Governance Starter

## Overview

Use this skill to keep reusable agent procedures valid, focused, and reviewable.

A skill is not a memory dump. It should describe when to use a workflow, how to run it, pitfalls, and how to verify success.

## When to Use

- Auditing a skill library.
- Creating or patching reusable workflows.
- Splitting oversized skills into router plus references.
- Removing duplicate or fragile procedure text.

## Common Pitfalls

1. Creating one-off skills for temporary tasks.
2. Hiding project status or private facts inside skills.
3. Editing high-risk procedures without reviewer gates.
4. Adding long logs instead of concise pitfalls.
5. Forgetting frontmatter validation.

## Verification Checklist

- [ ] `SKILL.md` frontmatter is valid.
- [ ] Trigger and non-trigger cases are clear.
- [ ] Procedure is reproducible.
- [ ] Pitfalls and verification are present.
- [ ] No secrets or private facts are included.
