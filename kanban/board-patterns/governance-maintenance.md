# Governance Maintenance Board Pattern

Use a board when audit findings need durable tracking, specialist work, or review.

## Columns / states

```text
Intake -> Ready -> Running -> Review -> Verify -> Done
Blocked is allowed for human approval or missing evidence.
```

## Standard card flow

1. **Inspect finding**: confirm the audit result and classify false positive vs real issue.
2. **Classify risk**: low, medium, or high.
3. **Patch/propose**: make the smallest scoped fix or write a proposal.
4. **Review**: independent reviewer for medium/high-risk changes.
5. **Verify**: rerun the audit or targeted validator.
6. **Close**: attach evidence and explain what changed.

## Card metadata

```yaml
risk: low|medium|high
target_surface: memory|skill|wiki|profile|cron|kanban
source_report: path/to/audit.json
requires_reviewer: true|false
verification_command: "python3 scripts/run_governance_checks.py ..."
```
