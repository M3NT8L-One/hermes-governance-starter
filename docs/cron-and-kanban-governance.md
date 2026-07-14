# Cron and Kanban Governance

Crons and Kanban boards are maintenance tools, not ownership goals.

## Crons

Quiet scheduled checks can detect:

- stale facts and duplicate memory lines
- missing docs or indexes
- broken wiki links
- stable skill source changes
- profile or bundle coverage gaps
- repeated audit or state failures

Most runs should stay silent. Quiet success protects the live chat path.

## Choose the ownership shape by surface

### Memory and broad drift

A deterministic audit plus fail-closed wake gate can be appropriate when source data changes continuously and periodic assessment is meaningful.

### Skills

Use one recurring content-driven steward:

```text
content manifest -> debounce -> validate -> review -> exact acknowledgment
```

Do not configure a separate recurring skill audit and recurring skill maintenance/triage agent. The sole steward may call deterministic validators during an event review.

The job should wake only for:

- a stable unacknowledged skill-governance content digest
- a malformed/unreadable steward state
- a deterministic validation or execution failure

Usage counters, prompt snapshots, reports, receipts, archives, caches, and runtime state are not source changes.

## Kanban boards

Kanban is the durable exception queue:

```text
material finding -> inspect -> classify risk -> fix/propose -> review -> verify -> close
```

Use a card when:

- work has multiple steps or owners
- a human decision or approval is required
- the fix materially affects future agent behavior
- the work must survive session restarts
- evidence and follow-up need durable tracking

Do not create a card for every steward wake, clean review, advisory finding, or generated drift. `scripts/run_governance_checks.py` therefore makes card drafting opt-in with `--seed-cards`.

## Layer responsibilities

| Layer | Best at |
|---|---|
| Deterministic script | hashing, validation, exact classifiers, receipts |
| Steward | stable change detection, retry suppression, exact acknowledgment |
| Reviewer | semantic correctness, overlap, placement, context cost |
| Ecology analysis | advisory cross-skill consolidation recommendations |
| Kanban | durable exceptions, human decisions, multi-step remediation |
| Reports | temporary evidence proving what happened |

## Quiet-success policy

```text
no content change -> wakeAgent false
unstable content change -> wakeAgent false
same unacknowledged digest inside retry window -> wakeAgent false
stable new digest -> wakeAgent true once
clean review -> exact digest acknowledged, no mutation/card required
malformed state or report -> wakeAgent true with class-only error
```

Governance prompts should disable generic post-turn memory/skill self-review. Otherwise a governance run can rewrite the surface that triggered it and create recursive churn.

## Retiring duplicate jobs

Disable duplicate schedules before enabling the steward. During migration, legacy scheduler entrypoints should exit `0` and print one stdout JSON tombstone with `wakeAgent: false`. Stderr-only or nonzero tombstones are not quiet scheduler contracts.
