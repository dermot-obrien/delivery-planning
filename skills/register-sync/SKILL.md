---
name: register-sync
description: "Keep YAML registers as the canonical master while editing Excel-friendly CSV projections bidirectionally. Checks three-way drift between YAML and CSV in both directions, validates Excel edits before patching only changed fields back into YAML, and preserves untouched nested fields. Use when exporting deliverables or capacity to CSV for Excel, checking whether YAML or CSV drifted, or syncing CSV edits back into YAML."
license: CC-BY-4.0 AND Apache-2.0. Content under CC BY 4.0, code under Apache-2.0; see LICENSE and NOTICE.
compatibility: "Python 3.11+ and PyYAML. Auto-detects AAW deliverables (WI-*/progress.yaml) and capacity.yaml, or reads custom mappings from .register-sync.yaml."
metadata:
  author: dermot-obrien
  version: "0.2.0"
  homepage: "https://github.com/dermot-obrien/delivery-planning"
---

# Register Sync

YAML stays the single canonical master; CSV files are editable Excel projections kept in step through a three-way baseline (`.sync-state.json`).

## Commands

Run from the workspace root (`<skill>` is this skill's directory):

| Goal | Command |
|---|---|
| Export YAML master to CSV (sets baseline) | `python <skill>/bin/sync.py export [--bom]` |
| Check drift in both directions (read-only) | `python <skill>/bin/sync.py status [--json]` |
| Preview bidirectional sync (dry run) | `python <skill>/bin/sync.py sync` |
| Apply safe bidirectional sync | `python <skill>/bin/sync.py sync --apply` |
| Resolve conflicts explicitly | `python <skill>/bin/sync.py sync --apply --prefer yaml` (or `--prefer csv`) |

Scope any command to one register with `--register <name>`.

Load on-demand references only when needed:
- Built-in presets (`deliverables`, `capacity`), custom `.register-sync.yaml` mappings and Excel rules: [references/mappings.md](references/mappings.md)
- Upgrading older `.register-sync.yaml` or `.sync-state.json` files (`schema_version < 1`): [references/migrate.md](references/migrate.md)

## Standing rules

1. YAML is the master: CSV owns only its declared flat columns. Never strip untouched nested YAML fields (`activities`, `tasks`, `blockers`, top-level settings).
2. Always run `status` or dry-run `sync` first and show the user the diff before passing `--apply`.
3. Never auto-resolve conflicts: when both YAML and CSV changed the same cell since the last sync, show `baseline`, `yaml` and `csv` values and ask the user whether to pass `--prefer yaml` or `--prefer csv`.
4. Never delete YAML rows silently: rows missing from CSV are flagged (`REMOVED IN CSV`) and kept in YAML unless the user explicitly approves `--allow-delete`.
5. Evergreen check: if `.register-sync.yaml` or `.sync-state.json` reports an older `schema_version`, read [references/migrate.md](references/migrate.md) and offer an in-place upgrade before syncing.
