# Fluid AAW Capacity Sanity Check

Default mode when working in an AI-Assisted Work repository (`.aaw-config.yaml` or `./change/work-items/`). No `skill-bindings.toml`, `work_item.yaml` or `work_plan.yaml` is required.

## Command

```bash
python <skill>/bin/quarter.py --sanity [--quarter Q2-FY27] [--capacity path/to/capacity.yaml] [--strict] [--json]
```

Omitting `--quarter` rolls up all active non-archived work items. `quarter.py` enters this mode automatically, without `--sanity`, when both conditions hold: no `.agents/skill-bindings.toml` (or `skill-bindings.toml`) is found at or above the workspace, and the workspace holds `.aaw-config.yaml` or `change/work-items/`. With a bindings file, or with neither of those, it runs register mode unless `--sanity` is given.

## Inputs (minimal, no derived totals)

1. Epics and deliverables:
   - Optional context-scoped `deliverables.yaml` backlog (`deliverables_backlog` in `.aaw-config.yaml`, or auto-detected at `change/deliverables.yaml` / `deliverables.yaml`): holds the full quarter-independent list of deliverables (`D001`, `D058`) for a delivery `context` (team, practice or programme), with mutable `epic_id` and `planning_period` fields.
   - Work items scanned directly from `{work_items_path}/WI-*/progress.yaml` (skipping `archive/`, `done` and `abandoned` unless `--include-done`):
     - Epics matching `planning_period == quarter` form the quarterly backlog (hydrated with matching items from `deliverables.yaml` when present).
     - `ongoing: true` epics and active standalone/cross-epic items (`planning_period: null`, optional `related_work_item_ids`) are shown separately so real demand stays visible.
2. Deliverable sizing (resolved in order; never hard-fails):
   - Inline `points` on the deliverable (`0` is valid for already-completed items).
   - Else `base_story_points` (or mapped `points` column) from optional `deliverables_register` in `.aaw-config.yaml`.
   - Else reported gently as unsized so you can size it in conversation.
3. Optional `capacity.yaml` (auto-discovered at `{planning_path}/{quarter}/capacity.yaml`, `{planning_path}/capacity.yaml`, or repo root):

```yaml
schema_version: 2
quarter: Q2-FY27
working_days: 60            # working days after holidays and shutdown
usable_fraction: 0.7        # focus factor (default 0.7)
person_days_per_point: 1.0  # days per point (default 1.0)
expected_absence_days: 0    # optional unplanned absence buffer per person
ad_hoc_reserve_pct: 15      # % reserved for ad hoc / cross-epic / ongoing work
team:
  - id: alex
    name: Alex
    allocation_pct: 100
    leave_days: 5
```

Every point total is calculated on the fly:
`available = max(0, working_days - leave_days - expected_absence_days) * (allocation_pct / 100) * usable_fraction / person_days_per_point`
`net_capacity = sum(available) * (1 - ad_hoc_reserve_pct / 100)`

## Interactive commitment workflow

1. Run `--sanity --quarter <label>` (read-only).
2. If any deliverables are unsized, ask the user for quick inline `points` (or a register `type`) and record them in each epic's `progress.yaml`.
3. Compare `Net capacity` against `Committed (approval: approved)` and `If all proposed added`. Also check per-owner headroom where deliverable `owner` is set.
4. Where proposed scope exceeds net capacity, present the exact gap and the largest or lowest-priority deliverables; let the user choose which to keep at `approval: approved`, leave at `approval: draft` (stretch), or move to the next quarter's `planning_period`.
5. Run with `--strict` only when you want an explicit CI gate ensuring committed deliverables fit within net capacity and none is unsized.
