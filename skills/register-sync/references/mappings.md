# Register mappings and Excel rules

Read this reference when configuring custom YAML <-> CSV registers in `.register-sync.yaml`, troubleshooting Excel formatting quirks, or resolving sync conflicts.

## Zero-config auto-detection

Without `.register-sync.yaml`, `sync.py` automatically discovers:

1. `deliverables` (preset `aaw-deliverables`):
   - Master YAML: every `WI-*/progress.yaml` under `work_items_path` (from `.aaw-config.yaml`, defaulting to `./change/work-items/`), skipping `archive/`.
   - CSV projection: `change/registers/deliverables.csv`.
   - Composite key: `work_item_id`, `deliverable_id`.
   - Read-only context columns (exported for Excel filtering/sorting, refreshed from YAML on sync): `epic_title`, `planning_period`, `ongoing`.
   - Editable columns: `name`, `type`, `owner`, `points`, `state`, `approval`, `approver`, `depends_on`.
   - Validation: `state` in `planned | drafted | in_review | accepted`; `approval` in `draft | sized | validated | approved`; `points` numeric; `depends_on` semicolon-separated list (`WI-001-D1; WI-001-D2`).

2. `capacity` (preset `capacity-team`):
   - Master YAML: `capacity.yaml` or `change/planning/capacity.yaml` (list key `team`).
   - CSV projection: `change/registers/capacity.csv`.
   - Key column: `member`.
   - Editable columns: `role`, `available_days`, `leave_days`, `allocation_pct`, `points_per_day`, `notes`.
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
    columns: [name, owner, status, tier]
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
