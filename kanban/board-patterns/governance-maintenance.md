# Governance Maintenance Board Pattern

Use a board only when a governance exception needs durable multi-step tracking, specialist work, or a human decision. Empty boards plus a quiet in-sync steward are healthy.

Do not make this board a second recurring skill-governance owner. The sole steward detects stable content changes and owns exact-digest acknowledgment.

## Columns / states

```text
Intake -> Ready -> Running -> Review -> Verify -> Done
Blocked is allowed for human approval or missing evidence.
```

## Standard card flow

1. **Inspect evidence**: confirm the event/finding and distinguish false positive, clean outcome, and real issue.
2. **Classify risk and provenance**: local, bundled/upstream, generated, or unknown.
3. **Patch/propose**: make the smallest exact-revision fix only for locally owned source.
4. **Review**: use an independent reviewer for material behavior changes.
5. **Verify**: rerun targeted tests/validators and reconcile the exact current digest.
6. **Close**: attach concise evidence; acknowledge the steward digest separately.

## Card metadata

```yaml
risk: low|medium|high
target_surface: memory|skill|wiki|profile|cron|kanban
source_evidence: relative/path/to/report-or-receipt.json
digest: "sha256:..."
ack_status: clean|applied|superseded
base_revision: "sha256:..."       # when mutation is proposed
result_revision: "sha256:..."     # after verified apply
requires_reviewer: true|false
verification_command: "python3 tests/validate_repo.py"
```

Do not paste source bodies, private paths, credentials, raw exceptions, or generated runtime state into cards.
