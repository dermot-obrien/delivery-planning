<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Register Sync (YAML master <-> CSV for Excel)

Editing 20 deliverables across 8 `WI-*/progress.yaml` files or tweaking a quarter's team rows in `capacity.yaml` is faster in Excel, while YAML remains far safer as the versioned, schema-validated master. `register-sync` bridges the two without dual-master drift.

## How it stays safe

- YAML is always the canonical master; CSV owns only its declared flat columns.
- Untouched nested YAML fields (`activities`, `tasks`, `blockers`, `evidence`, top-level `capacity.yaml` settings) are never stripped or overwritten.
- A baseline snapshot (`change/registers/.sync-state.json`) enables genuine three-way diffing:
  - YAML changed only -> pushed to CSV.
  - CSV changed only (in Excel) -> validated and patched back into YAML.
  - Both changed on different columns -> merged cleanly.
  - Both changed on the same cell -> flagged as a `CONFLICT` showing `baseline`, `yaml` and `csv`; nothing is overwritten until you pass `--prefer yaml` or `--prefer csv`.
- Rows missing from CSV are flagged (`REMOVED IN CSV`) and never deleted from YAML unless you explicitly pass `--allow-delete`.

## Typical workflow

```bash
# 1. Export CSV projections from YAML master (--bom helps Windows Excel display UTF-8 cleanly)
python .agents/skills/register-sync/bin/sync.py export --bom

# 2. Edit change/registers/deliverables.csv or capacity.csv in Excel

# 3. Check drift in both directions (read-only)
python .agents/skills/register-sync/bin/sync.py status

# 4. Preview changes, then apply
python .agents/skills/register-sync/bin/sync.py sync
python .agents/skills/register-sync/bin/sync.py sync --apply --bom
```

See [skills/register-sync/references/mappings.md](../skills/register-sync/references/mappings.md) for zero-config presets and custom `.register-sync.yaml` mappings for any YAML list register.
