# Data Contract

## Fluid AAW mode (`schema_version: 2`, default)

Reads `.aaw-config.yaml` at the workspace root (all keys optional):
- `work_items_path`: default `./change/work-items/` (scans `WI-*/progress.yaml`, skipping `archive/`)
- `planning_path`: default `./change/planning/`
- `deliverables_register`: optional CSV or YAML path (or map with `path`, `id_column`, `columns.points`)

### `progress.yaml` fields read per epic

- An epic may span quarters. `planning_period` names the quarter its current slice is committed to; the planner reads the epics whose `planning_period` is the quarter being planned, and the figures it reads (`budget_points`, `planned_points`, `flows`, the deliverables' sizes) are that slice's. An earlier slice is kept on its quarter's generated card.
- Epic: `work_item_id`, `title`, `status`, `work_item_level`, `ongoing`, `planning_period`, `approval`, `related_work_item_ids`, `deliverables`, plus optional `budget_points`, `planned_points`, `lane`, `flows`, `home`, `site_route`.
- Deliverable: `id`, `name`, `type` (optional register ID), `points` (inline size, optional), `owner`, `state`, `approval`, `actual_points`, `stage`.

### `capacity.yaml` (`QuarterCapacity` in `ontology/delivery.schema.json`)

Inputs only; no derived totals stored:
- Required: `quarter`, `working_days`, `team` (each item: `name`, optional `id`, `role`, `allocation_pct` default `100`, `leave_days` default `0`).
- Optional: `schema_version` (`2`), `usable_fraction` (default `0.7`), `person_days_per_point` (default `1.0`), `expected_absence_days` (default `0`), `ad_hoc_reserve_pct` (default `0`), `notes`.

## Formal register mode (`schema_version: 1`, optional)

Declared in `[suite.quarter-planning]` of `.agents/skill-bindings.toml` (six required paths: `basis`, `calendar`, `resourcing`, `sources`, `register`, `quarterDir`; optional: `ladder`, `epicsDir`, `cardsDir`, `workItemsDir`, `requests`, `products`, `siteUrl`, `externalRefSystem`, `playbook`, `commands`, `slugPattern`, `quarterLabel`, `tolerance`, `approvalStages`, `requestStatuses`). Full column schemas are in `ontology/delivery.schema.json` and the repository's `docs/references/`.

A calendar row whose `type` is `sprint` may carry an optional `budget_share`. On the products CSV, `platform` resolves to a platform when the value matches the default pattern `PL-NNN`. Any other text does not resolve. See the [platform roadmap](../../../docs/references/platform-roadmap.md) and the [budget model](../../../docs/references/budget-model.md).
