#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Dermot O'Brien
# SPDX-License-Identifier: Apache-2.0
"""CLI for register-sync: YAML-master <-> CSV three-way register synchronisation.

Commands:
  export   Project YAML master -> CSV and record the sync baseline.
  status   Read-only 3-way check of both YAML -> CSV and CSV -> YAML drift.
  sync     Preview (default) or apply (--apply) safe bidirectional sync.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_ROOT, "src"))

from engine import (  # noqa: E402
    apply_csv_changes_to_yaml,
    compute_diff,
    has_drift,
    load_config,
    load_state,
    save_state,
    write_csv_from_yaml,
)


def _select_specs(specs, register_name):
    if not register_name:
        return specs
    selected = [s for s in specs if s.name == register_name]
    if not selected:
        names = ", ".join(s.name for s in specs) or "(none)"
        raise SystemExit(f"register-sync: unknown register {register_name!r}; available: {names}")
    return selected


def _format_diff(diff: dict) -> list[str]:
    lines = [f"[{diff['register']}] {diff['csv_path']}"]
    if diff["csv_missing"]:
        lines.append("  CSV missing: run 'export' to create it from YAML master.")
        return lines
    for err in diff["errors"]:
        lines.append(f"  ERROR: {err}")
    for warn in diff["readonly_warnings"]:
        lines.append(
            f"  WARN (read-only column ignored): {warn['key']}.{warn['col']} "
            f"CSV={warn['csv']!r} vs YAML={warn['yaml']!r}"
        )
    if diff["no_baseline"]:
        lines.append("  NO BASELINE: both YAML and CSV exist and differ. Run 'sync --apply --prefer yaml' or '--prefer csv'.")
    for ch in diff["yaml_only"]:
        lines.append(f"  YAML -> CSV: {ch['key']}.{ch['col']}: {ch['csv']!r} -> {ch['yaml']!r}")
    for rk in diff["added_in_yaml"]:
        lines.append(f"  YAML -> CSV (added row): {rk}")
    for rk in diff["removed_in_yaml"]:
        lines.append(f"  YAML -> CSV (removed row): {rk}")
    for ch in diff["csv_only"]:
        lines.append(f"  CSV -> YAML: {ch['key']}.{ch['col']}: {ch['yaml']!r} -> {ch['csv']!r}")
    for rk in diff["added_in_csv"]:
        lines.append(f"  CSV -> YAML (added row): {rk}")
    for rk in diff["removed_in_csv"]:
        lines.append(f"  REMOVED IN CSV (kept in YAML unless --allow-delete): {rk}")
    for c in diff["conflicts"]:
        lines.append(
            f"  CONFLICT: {c['key']}.{c['col']} "
            f"(baseline={c['baseline']!r}, yaml={c['yaml']!r}, csv={c['csv']!r})"
        )
    if not has_drift(diff) and not diff["errors"] and not diff["readonly_warnings"]:
        lines.append("  IN SYNC")
    return lines


def _serialisable_diff(diff: dict) -> dict:
    return {k: v for k, v in diff.items() if k not in ("yaml_rows", "yaml_ro", "csv_rows")}


def cmd_export(args, specs, state, state_path, warnings) -> int:
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    summary = []
    for spec in specs:
        baseline = state["registers"].get(spec.name)
        diff = compute_diff(spec, baseline)
        unsynced_csv = bool(diff["csv_only"] or diff["added_in_csv"] or diff["conflicts"])
        if unsynced_csv and not args.force:
            print(
                f"register-sync: refusing to overwrite unsynced CSV edits in {spec.csv_path}. "
                "Run 'status' / 'sync --apply' first, or pass --force to overwrite from YAML master.",
                file=sys.stderr,
            )
            return 2
        snapshot = write_csv_from_yaml(spec, bom=args.bom)
        state["registers"][spec.name] = snapshot
        summary.append({"register": spec.name, "csv_path": spec.csv_path, "rows": len(snapshot)})
        if not args.json:
            print(f"exported {spec.name}: {len(snapshot)} row(s) -> {spec.csv_path}")
    save_state(state_path, state)
    if args.json:
        print(json.dumps({"action": "export", "registers": summary, "warnings": warnings}, indent=2))
    return 0


def cmd_status(args, specs, state, warnings) -> int:
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    diffs = [compute_diff(spec, state["registers"].get(spec.name)) for spec in specs]
    any_err_or_conflict = any(d["errors"] or d["conflicts"] for d in diffs)
    any_drift = any(has_drift(d) for d in diffs)

    if args.json:
        print(json.dumps({"action": "status", "registers": [_serialisable_diff(d) for d in diffs], "warnings": warnings}, indent=2))
    else:
        for d in diffs:
            print("\n".join(_format_diff(d)))

    if any_err_or_conflict:
        return 2
    if any_drift:
        return 1
    return 0


def cmd_sync(args, specs, state, state_path, warnings) -> int:
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)

    diffs = [(spec, compute_diff(spec, state["registers"].get(spec.name))) for spec in specs]

    # Check validation errors first across all selected registers.
    if any(d["errors"] for _, d in diffs):
        if args.json:
            print(json.dumps({"action": "sync", "applied": False, "registers": [_serialisable_diff(d) for _, d in diffs], "warnings": warnings}, indent=2))
        else:
            for _, d in diffs:
                print("\n".join(_format_diff(d)))
            print("register-sync: aborted due to CSV validation errors (YAML untouched).", file=sys.stderr)
        return 2

    # Check unresolved conflicts.
    if any(d["conflicts"] for _, d in diffs) and not args.prefer:
        if args.json:
            print(json.dumps({"action": "sync", "applied": False, "registers": [_serialisable_diff(d) for _, d in diffs], "warnings": warnings}, indent=2))
        else:
            for _, d in diffs:
                print("\n".join(_format_diff(d)))
            print(
                "register-sync: conflicts found; re-run with --prefer yaml (master wins) "
                "or --prefer csv (Excel wins), or resolve manually.",
                file=sys.stderr,
            )
        return 2

    if not args.apply:
        if args.json:
            print(json.dumps({"action": "sync", "applied": False, "dry_run": True, "registers": [_serialisable_diff(d) for _, d in diffs], "warnings": warnings}, indent=2))
        else:
            for _, d in diffs:
                print("\n".join(_format_diff(d)))
            if any(has_drift(d) for _, d in diffs):
                print("\nDry run: no files changed. Re-run with --apply to write changes.")
        return 0

    results = []
    for spec, d in diffs:
        touched_yaml = []
        if not d["csv_missing"]:
            touched_yaml = apply_csv_changes_to_yaml(
                spec,
                d,
                prefer=args.prefer,
                allow_delete=args.allow_delete,
            )
        snapshot = write_csv_from_yaml(spec, bom=args.bom)
        state["registers"][spec.name] = snapshot
        results.append(
            {
                "register": spec.name,
                "touched_yaml": touched_yaml,
                "csv_path": spec.csv_path,
                "rows": len(snapshot),
                "readonly_warnings": d["readonly_warnings"],
            }
        )
        if not args.json:
            print(
                f"synced {spec.name}: updated {len(touched_yaml)} YAML file(s), "
                f"refreshed {spec.csv_path} ({len(snapshot)} row(s))"
            )
            for w in d["readonly_warnings"]:
                print(f"  note: read-only column {w['key']}.{w['col']} refreshed from YAML ({w['yaml']!r})")

    save_state(state_path, state)
    if args.json:
        print(json.dumps({"action": "sync", "applied": True, "registers": results, "warnings": warnings}, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", default=argparse.SUPPRESS, help="Workspace root directory (default: current directory)")
    common.add_argument("--config", default=argparse.SUPPRESS, help="Path to .register-sync.yaml (default: <root>/.register-sync.yaml)")
    common.add_argument("--register", default=argparse.SUPPRESS, help="Operate on a single named register")
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Emit JSON output")

    parser = argparse.ArgumentParser(
        prog="sync.py",
        description="Three-way YAML-master <-> CSV register sync for delivery planning.",
        parents=[common],
    )
    parser.set_defaults(root=".", config=None, register=None, json=False)

    sub = parser.add_subparsers(dest="command", required=True)

    p_exp = sub.add_parser("export", parents=[common], help="Project YAML master -> CSV and record sync baseline")
    p_exp.add_argument("--force", action="store_true", help="Overwrite CSV even if it has unsynced edits")
    p_exp.add_argument("--bom", action="store_true", help="Write UTF-8 BOM for Windows Excel compatibility")

    sub.add_parser("status", parents=[common], help="Read-only 3-way drift check in both directions")

    p_sync = sub.add_parser("sync", parents=[common], help="Preview (default) or apply (--apply) safe bidirectional sync")
    p_sync.add_argument("--apply", action="store_true", help="Apply changes to YAML and CSV (dry run without this)")
    p_sync.add_argument("--prefer", choices=("yaml", "csv"), help="Resolve conflicts in favour of yaml (master) or csv")
    p_sync.add_argument("--allow-delete", action="store_true", help="Allow rows deleted in CSV to be deleted from YAML")
    p_sync.add_argument("--bom", action="store_true", help="Write UTF-8 BOM when refreshing CSV")

    args = parser.parse_args(argv)
    root = os.path.abspath(args.root)
    specs, state_path, cfg_warnings = load_config(root, args.config)
    if not specs:
        print(
            "register-sync: no registers found. Add .register-sync.yaml, an AAW workspace "
            "(change/work-items/), or capacity.yaml.",
            file=sys.stderr,
        )
        return 1
    specs = _select_specs(specs, args.register)
    state, state_warnings = load_state(state_path)
    warnings = cfg_warnings + state_warnings

    if args.command == "export":
        return cmd_export(args, specs, state, state_path, warnings)
    if args.command == "status":
        return cmd_status(args, specs, state, warnings)
    return cmd_sync(args, specs, state, state_path, warnings)


if __name__ == "__main__":
    raise SystemExit(main())
