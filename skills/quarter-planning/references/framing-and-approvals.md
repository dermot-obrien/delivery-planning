# Framing, Approval Stages and Quarter Close

Load this reference when framing epics against a definition ladder, advancing approval stages, or closing a quarter.

## Approval stages

Default progression (customisable via `approvalStages` in register mode):
- `draft`: written, not yet sized or agreed (default when absent)
- `sized`: points agreed on deliverables / epic
- `validated`: checked and ready for commitment
- `approved`: committed (distinct from deliverable `state`: `planned | drafted | in_review | accepted`)

Only advance `approval` on the user's explicit say-so. In fluid AAW mode, partial approval within an epic is fine (for example committing core deliverables as `approved` while leaving stretch deliverables at `draft`). In strict register mode (Section 7), an epic cannot be more advanced than its least advanced product or approved before its `WorkPlan`.

## Definition ladder framing (optional)

Where a workspace maintains a definition ladder (`ladder` CSV with `stage`, `name`, `description`, least defined first):
- Record on the epic: `lane` (one capability area), `flows` (each with `flow`, `stage_from`, `stage_to`, optional `stage_reached`), `advances_criterion_ids` and optional `home`.
- Record optional `stage` (and `stage_reason`) on each deliverable to place it in a stage grid cell (`stage-grid` skill).
- Flows must move up the ladder (never down) using stages named in the ladder.

## Closing a quarter

At quarter end, record on the model records:
- `actual_points` on completed deliverables (what they actually took, to inform future sizing or recalibrating `deliverables_register`).
- `stage_reached` on each flow (based on evidence, not effort spent) if using a ladder.

In register mode, recording either activates Section 9 (committed vs reached, planned vs actual, mean actual/base ratio per type). Carry unfinished deliverables forward into the next quarter's `planning_period`, archive closed bounded epics under `archive/`, and return `ongoing: true` epics to `idle`.
