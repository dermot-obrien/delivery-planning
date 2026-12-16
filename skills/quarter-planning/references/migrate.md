# Migrating Older Delivery Planning Files

Load this reference only when a workspace's `capacity.yaml` has `schema_version < 2`, or when the user wants to upgrade a legacy 3-CSV / `work_item.yaml` workspace (`schema_version: 1` register mode) to fluid AAW-native `capacity.yaml` (`schema_version: 2`).

## Format history

| Version | What changed |
|---|---|
| `1` | Six mandatory bindings in `.agents/skill-bindings.toml`, three quarterly CSVs (`calendar`, `planning-basis`, `resourcing`) with hand-declared totals, `work_item.yaml` + `work_plan.yaml` |
| `2` | AAW-native mode reading `WI-*/progress.yaml` via `.aaw-config.yaml`, single inputs-only `capacity.yaml` (no derived totals), inline deliverable sizing with optional `deliverables_register`, advisory sanity checks by default (`--strict` optional), support for `ongoing` epics and ad hoc reserve |

## Principles

1. Never force a migration: `schema_version: 1` workspaces using `.agents/skill-bindings.toml` remain fully supported by `quarter.py`. Read-only checks never modify files.
2. Upgrade only when editing or when asked: when a user starts a new quarter or asks to simplify an older workspace, offer a clean upgrade to `schema_version: 2`.
3. Preserve all real inputs and decisions, drop only redundant derived totals:
   - From `calendar.csv`, `planning-basis.csv` and `resourcing.csv`: extract `working_days`, `usable_fraction`, `person_days_per_point`, `expected_absence_days` and each team member's `id`, `name`, `allocation_pct` and `leave_days` into `capacity.yaml` (`schema_version: 2`). Drop derived columns (`gross_capacity_points`, `adjustment_points`, `enabler_capacity_points`, `quarter_budget_points`).
   - Carry any `basis` reasoning prose into `capacity.yaml`'s `notes` field so assumptions stay auditable.
   - For epics living only in `work_item.yaml`: confirm with the user before creating `WI-NNN-<slug>/progress.yaml` (schema v4) and `scope.md` folders; never delete `work_item.yaml` until the user verifies the migrated output.
4. Keep `progress.yaml` upgrades with `work`: if an epic's `progress.yaml` is below `schema_version: 4`, let the `work` skill's migration flow upgrade it rather than rewriting unrelated fields here.
