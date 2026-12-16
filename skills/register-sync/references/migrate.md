# Migrating older register-sync files

Load this reference only when `.register-sync.yaml` or `.sync-state.json` is missing `schema_version` or carries an older version than the current skill expects (`schema_version: 1`).

## Current versions

- `.register-sync.yaml`: `schema_version: 1`
- `.sync-state.json`: `schema_version: 1`

## Upgrade procedure (never rewrite silently)

1. Run `python <skill>/bin/sync.py status` first to see whether YAML and CSV are currently in sync.
2. If `.register-sync.yaml` lacks `schema_version`, propose adding `schema_version: 1` at the top and confirm with the user before writing.
3. If `.sync-state.json` is missing or predates `schema_version: 1`:
   - If YAML and CSV match, run `python <skill>/bin/sync.py export` to write a clean `schema_version: 1` baseline.
   - If both exist and differ, review the `NO BASELINE` diff with the user and run `python <skill>/bin/sync.py sync --apply --prefer yaml` (YAML master wins) or `--prefer csv` (Excel edits win) to establish the baseline safely.
4. Future schema bumps (`schema_version: 2+`) will append non-destructive upgrade steps here so workspaces upgrade on demand without breaking older files.
