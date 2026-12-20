# Register mappings and Excel rules

Read this reference when configuring custom YAML <-> CSV registers in `.register-sync.yaml`, troubleshooting Excel formatting quirks, or resolving sync conflicts.

## Zero-config auto-detection

Without `.register-sync.yaml`, `sync.py` automatically discovers:

1. `deliverables` (preset `deliverables-backlog` when `deliverables.yaml` / `change/deliverables.yaml` / `deliverables_backlog` exists; otherwise preset `aaw-deliverables`):
   - Backlog mode (`deliverables-backlog`): reads a context-scoped `deliverables.yaml` (`list_key: deliverables`, key `id` such as `D001`, `D058`), projecting editable columns `name`, `epic_id`, `planning_period`, `type`, `owner`, `points`, `state`, `approval`, `approver`, `depends_on` <-> `change/registers/deliverables.csv`. Reassigning `epic_id` or `planning_period` in Excel syncs cleanly back to `deliverables.yaml` without changing the deliverable ID.
   - Embedded mode (`aaw-deliverables`): reads every `WI-*/progress.yaml` under `work_items_path` (skipping `archive/`), projecting composite key `work_item_id`, `deliverable_id`, read-only context columns `epic_title`, `planning_period`, `ongoing`, and editable columns `name`, `type`, `owner`, `points`, `state`, `approval`, `approver`, `depends_on` <-> `change/registers/deliverables.csv`.
   - Validation: `state` in `planned | drafted | in_review | accepted`; `approval` in `draft | sized | validated | approved`; `points` numeric; `depends_on` semicolon-separated list (`D001; D012`).

2. `capacity` (preset `capacity-team`):
   - Master YAML: `capacity.yaml` or `change/planning/capacity.yaml` (list key `team`).
   - CSV projection: `change/registers/capacity.csv`.
   - Key column: `id`, as in the delivery ontology's `TeamMemberCapacity` (`capacity.yaml` schema version 2).
   - Editable columns: `name`, `role`, `allocation_pct`, `leave_days`, `notes`.
   - Top-level keys in `capacity.yaml` (`schema_version`, `quarter`, `working_days`, `usable_fraction`, `person_days_per_point`, `ad_hoc_reserve_pct`) stay untouched.

## Custom `.register-sync.yaml`

Place `.register-sync.yaml` at the workspace root to override CSV paths or add any other YAML list register (products, feature requests, risks, assumptions, deliverable types):

```yaml
schema_version: 1
state_file: change/registers/.sync-state.json
registers:
  - name: deliverables
    preset: aaw-deliverables
    csv: change/registers/deliverables.csv
  - name: capacity
    preset: capacity-team
    yaml: change/planning/capacity.yaml
    csv: change/registers/capacity.csv
  - name: products
    kind: yaml-list
    yaml: planning/model/products.yaml
    list_key: products          # omit if the YAML root is a list
    key: id
    columns: [name, platform, team, status]  # Product's name, platform and team; status is the workspace's own
    list_columns: [tags]        # optional semicolon-separated lists
    numeric_columns: [priority] # optional numeric coercion
    bool_columns: [active]      # optional true/false coercion
    enum_columns:
      status: [proposed, active, retired]
    csv: change/registers/products.csv
```

## Excel compatibility rules

- Use `--bom` on `export` or `sync --apply` if contributors double-click CSVs in Windows Excel so UTF-8 symbols (such as currency symbols or accented names) display cleanly. Reading always accepts both plain UTF-8 and UTF-8 BOM (`utf-8-sig`).
- Trailing blank rows, stray whitespace, Excel booleans (`TRUE` / `FALSE`) and `.0` floats (`10.0` -> `10`) are normalised automatically.
- Semicolons (`; `) separate list items in CSV cells (`depends_on`, `tags`); commas are accepted on import when no semicolon is present.
- Invalid enums, non-numeric values in numeric columns, duplicate keys or unknown `work_item_id` values abort the sync before any YAML file is touched.

## Exit codes

- `0`: in sync (for `status`), or export / dry-run / sync succeeded.
- `1`: drift detected (`status`), or no registers found.
- `2`: validation error, conflict requiring `--prefer yaml|csv`, or `export` refused to overwrite unsynced CSV edits (pass `--force` to override).
