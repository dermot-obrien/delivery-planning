# SPDX-FileCopyrightText: 2026 Dermot O'Brien
# SPDX-License-Identifier: Apache-2.0
"""Three-way YAML-master <-> CSV register sync engine.

YAML stays the canonical source of truth; CSV projections let you bulk-edit
tabular slices in Excel and pull only changed, validated cells back into YAML
without losing untouched nested fields (activities, tasks, blockers, scope).
"""
from __future__ import annotations

import csv
import glob
import json
import os
from dataclasses import dataclass, field
from typing import Any

import yaml

CURRENT_CONFIG_SCHEMA = 1
CURRENT_STATE_SCHEMA = 1

DELIVERABLE_STATES = ("planned", "drafted", "in_review", "accepted")
APPROVAL_STAGES = ("draft", "sized", "validated", "approved")

AAW_DELIVERABLE_READONLY = ("epic_title", "planning_period", "ongoing")
AAW_DELIVERABLE_EDITABLE = (
    "name",
    "type",
    "owner",
    "points",
    "state",
    "approval",
    "approver",
    "depends_on",
)

CAPACITY_TEAM_EDITABLE = (
    "role",
    "available_days",
    "leave_days",
    "allocation_pct",
    "points_per_day",
    "notes",
)

BACKLOG_DELIVERABLE_EDITABLE = (
    "name",
    "epic_id",
    "planning_period",
    "type",
    "owner",
    "points",
    "state",
    "approval",
    "approver",
    "depends_on",
)


@dataclass
class RegisterSpec:
    name: str
    kind: str  # "aaw-deliverables" or "yaml-list"
    csv_path: str
    yaml_path: str | None = None
    work_items_dir: str | None = None
    list_key: str | None = None
    key_columns: tuple[str, ...] = ("id",)
    readonly_columns: tuple[str, ...] = ()
    editable_columns: tuple[str, ...] = ()
    numeric_columns: tuple[str, ...] = ()
    bool_columns: tuple[str, ...] = ()
    list_columns: tuple[str, ...] = ()
    enum_columns: dict[str, tuple[str, ...]] = field(default_factory=dict)

    @property
    def all_columns(self) -> tuple[str, ...]:
        return self.key_columns + self.readonly_columns + self.editable_columns

    def col_type(self, col: str) -> str:
        if col in self.list_columns:
            return "list"
        if col in self.numeric_columns:
            return "num"
        if col in self.bool_columns:
            return "bool"
        return "str"


def _expand(raw: str | None, root: str, tenant: str | None) -> str | None:
    if not raw:
        return None
    s = str(raw).replace("{tenant}", tenant or "default")
    return s if os.path.isabs(s) else os.path.normpath(os.path.join(root, s))


def _load_aaw_work_items_dir(root: str) -> str | None:
    cfg_path = os.path.join(root, ".aaw-config.yaml")
    if os.path.isfile(cfg_path):
        with open(cfg_path, encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh) or {}
        tenant = cfg.get("tenant")
        wi_dir = _expand(cfg.get("work_items_path"), root, tenant)
        if wi_dir and os.path.isdir(wi_dir):
            return wi_dir
    default_dir = os.path.join(root, "change", "work-items")
    return default_dir if os.path.isdir(default_dir) else None


def _find_deliverables_backlog(root: str) -> str | None:
    cfg_path = os.path.join(root, ".aaw-config.yaml")
    if os.path.isfile(cfg_path):
        with open(cfg_path, encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh) or {}
        tenant = cfg.get("tenant")
        bp = _expand(cfg.get("deliverables_backlog"), root, tenant)
        if bp and os.path.isfile(bp):
            return bp
    for rel in (os.path.join("change", "deliverables.yaml"), "deliverables.yaml"):
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            return p
    return None


def _make_backlog_spec(
    root: str,
    name: str = "deliverables",
    yaml_rel: str | None = None,
    csv_rel: str = os.path.join("change", "registers", "deliverables.csv"),
) -> RegisterSpec:
    csv_path = csv_rel if os.path.isabs(csv_rel) else os.path.normpath(os.path.join(root, csv_rel))
    if yaml_rel:
        yaml_path = yaml_rel if os.path.isabs(yaml_rel) else os.path.normpath(os.path.join(root, yaml_rel))
    else:
        yaml_path = _find_deliverables_backlog(root) or os.path.join(root, "change", "deliverables.yaml")
    return RegisterSpec(
        name=name,
        kind="yaml-list",
        csv_path=csv_path,
        yaml_path=yaml_path,
        list_key="deliverables",
        key_columns=("id",),
        editable_columns=BACKLOG_DELIVERABLE_EDITABLE,
        numeric_columns=("points",),
        list_columns=("depends_on",),
        enum_columns={
            "state": DELIVERABLE_STATES,
            "approval": APPROVAL_STAGES,
        },
    )


def _find_capacity_yaml(root: str) -> str | None:
    for rel in ("capacity.yaml", os.path.join("change", "planning", "capacity.yaml")):
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            return p
    return None


def _make_deliverables_spec(
    root: str,
    name: str = "deliverables",
    csv_rel: str = os.path.join("change", "registers", "deliverables.csv"),
    work_items_dir: str | None = None,
) -> RegisterSpec:
    csv_path = csv_rel if os.path.isabs(csv_rel) else os.path.normpath(os.path.join(root, csv_rel))
    wi_dir = work_items_dir or _load_aaw_work_items_dir(root) or os.path.join(root, "change", "work-items")
    return RegisterSpec(
        name=name,
        kind="aaw-deliverables",
        csv_path=csv_path,
        work_items_dir=wi_dir,
        key_columns=("work_item_id", "deliverable_id"),
        readonly_columns=AAW_DELIVERABLE_READONLY,
        editable_columns=AAW_DELIVERABLE_EDITABLE,
        numeric_columns=("points",),
        list_columns=("depends_on",),
        enum_columns={
            "state": DELIVERABLE_STATES,
            "approval": APPROVAL_STAGES,
        },
    )


def _make_capacity_spec(
    root: str,
    name: str = "capacity",
    yaml_rel: str | None = None,
    csv_rel: str = os.path.join("change", "registers", "capacity.csv"),
) -> RegisterSpec:
    csv_path = csv_rel if os.path.isabs(csv_rel) else os.path.normpath(os.path.join(root, csv_rel))
    if yaml_rel:
        yaml_path = yaml_rel if os.path.isabs(yaml_rel) else os.path.normpath(os.path.join(root, yaml_rel))
    else:
        yaml_path = _find_capacity_yaml(root) or os.path.join(root, "capacity.yaml")
    return RegisterSpec(
        name=name,
        kind="yaml-list",
        csv_path=csv_path,
        yaml_path=yaml_path,
        list_key="team",
        key_columns=("member",),
        editable_columns=CAPACITY_TEAM_EDITABLE,
        numeric_columns=("available_days", "leave_days", "allocation_pct", "points_per_day"),
    )


def load_config(root: str, config_path: str | None = None) -> tuple[list[RegisterSpec], str, list[str]]:
    """Return (register_specs, state_file_path, warnings)."""
    warnings: list[str] = []
    cfg_file = config_path or os.path.join(root, ".register-sync.yaml")
    default_state = os.path.normpath(os.path.join(root, "change", "registers", ".sync-state.json"))

    if os.path.isfile(cfg_file):
        with open(cfg_file, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        if not isinstance(raw, dict):
            raise ValueError(f"{cfg_file}: expected a YAML mapping")
        sv = raw.get("schema_version")
        if sv is None or (isinstance(sv, int) and sv < CURRENT_CONFIG_SCHEMA):
            warnings.append(
                f"{os.path.basename(cfg_file)} has schema_version {sv!r} (< {CURRENT_CONFIG_SCHEMA}); "
                "see references/migrate.md to upgrade."
            )
        state_rel = raw.get("state_file")
        state_path = (
            state_rel if (state_rel and os.path.isabs(state_rel))
            else os.path.normpath(os.path.join(root, state_rel)) if state_rel
            else default_state
        )
        specs: list[RegisterSpec] = []
        for idx, entry in enumerate(raw.get("registers") or []):
            if not isinstance(entry, dict):
                raise ValueError(f"{cfg_file}: registers[{idx}] must be a mapping")
            preset = entry.get("preset")
            name = str(entry.get("name") or preset or f"register-{idx + 1}")
            if preset == "deliverables-backlog":
                specs.append(
                    _make_backlog_spec(
                        root,
                        name=name,
                        yaml_rel=entry.get("yaml"),
                        csv_rel=entry.get("csv", os.path.join("change", "registers", f"{name}.csv")),
                    )
                )
            elif preset == "aaw-deliverables":
                wi_dir = entry.get("work_items_path")
                if wi_dir and not os.path.isabs(wi_dir):
                    wi_dir = os.path.normpath(os.path.join(root, wi_dir))
                specs.append(
                    _make_deliverables_spec(
                        root,
                        name=name,
                        csv_rel=entry.get("csv", os.path.join("change", "registers", f"{name}.csv")),
                        work_items_dir=wi_dir,
                    )
                )
            elif preset == "capacity-team":
                specs.append(
                    _make_capacity_spec(
                        root,
                        name=name,
                        yaml_rel=entry.get("yaml"),
                        csv_rel=entry.get("csv", os.path.join("change", "registers", f"{name}.csv")),
                    )
                )
            else:
                kind = entry.get("kind", "yaml-list")
                if kind != "yaml-list":
                    raise ValueError(f"{cfg_file}: unknown kind {kind!r} on register {name!r}")
                yaml_rel = entry.get("yaml")
                csv_rel = entry.get("csv")
                if not yaml_rel or not csv_rel:
                    raise ValueError(f"{cfg_file}: register {name!r} requires 'yaml' and 'csv'")
                key_raw = entry.get("key", "id")
                key_cols = (str(key_raw),) if isinstance(key_raw, str) else tuple(str(k) for k in key_raw)
                edit_cols = tuple(str(c) for c in (entry.get("columns") or []) if str(c) not in key_cols)
                ro_cols = tuple(str(c) for c in (entry.get("readonly_columns") or []))
                enum_raw = entry.get("enum_columns") or {}
                enum_cols = {str(k): tuple(str(v) for v in vals) for k, vals in enum_raw.items()}
                specs.append(
                    RegisterSpec(
                        name=name,
                        kind="yaml-list",
                        yaml_path=yaml_rel if os.path.isabs(yaml_rel) else os.path.normpath(os.path.join(root, yaml_rel)),
                        csv_path=csv_rel if os.path.isabs(csv_rel) else os.path.normpath(os.path.join(root, csv_rel)),
                        list_key=entry.get("list_key"),
                        key_columns=key_cols,
                        readonly_columns=ro_cols,
                        editable_columns=edit_cols,
                        numeric_columns=tuple(str(c) for c in (entry.get("numeric_columns") or [])),
                        bool_columns=tuple(str(c) for c in (entry.get("bool_columns") or [])),
                        list_columns=tuple(str(c) for c in (entry.get("list_columns") or [])),
                        enum_columns=enum_cols,
                    )
                )
        return specs, state_path, warnings

    # Zero-config auto-detection for AAW and delivery-planning workspaces.
    specs = []
    backlog_yaml = _find_deliverables_backlog(root)
    if backlog_yaml:
        specs.append(_make_backlog_spec(root, yaml_rel=backlog_yaml))
    else:
        wi_dir = _load_aaw_work_items_dir(root)
        if wi_dir:
            specs.append(_make_deliverables_spec(root, work_items_dir=wi_dir))
    cap_yaml = _find_capacity_yaml(root)
    if cap_yaml:
        specs.append(_make_capacity_spec(root, yaml_rel=cap_yaml))
    return specs, default_state, warnings


def to_cell(value: Any, col_type: str) -> str:
    if value is None:
        return ""
    if col_type == "list":
        if isinstance(value, (list, tuple)):
            return "; ".join(str(x).strip() for x in value if str(x).strip())
        return str(value).strip()
    if col_type == "bool":
        if isinstance(value, bool):
            return "true" if value else "false"
        return str(value).strip().lower()
    if col_type == "num":
        if isinstance(value, bool):
            return str(value).lower()
        try:
            f = float(value)
            if f.is_integer():
                return str(int(f))
            return f"{f:g}"
        except (TypeError, ValueError):
            return str(value).strip()
    return str(value).strip()


def from_cell(
    raw: str,
    col_type: str,
    enum_values: tuple[str, ...] | None = None,
) -> tuple[Any, str | None]:
    s = (raw or "").strip()
    if s == "":
        return None, None
    if col_type == "list":
        sep = ";" if ";" in s else ","
        items = [part.strip() for part in s.split(sep) if part.strip()]
        return items, None
    if col_type == "bool":
        low = s.lower()
        if low in ("true", "yes", "1"):
            return True, None
        if low in ("false", "no", "0"):
            return False, None
        return None, f"expected boolean (true/false), got {raw!r}"
    if col_type == "num":
        try:
            f = float(s)
        except ValueError:
            return None, f"expected number, got {raw!r}"
        return (int(f) if f.is_integer() else f), None
    if enum_values:
        by_lower = {v.lower(): v for v in enum_values}
        if s.lower() in by_lower:
            return by_lower[s.lower()], None
        return None, f"expected one of {', '.join(enum_values)}, got {raw!r}"
    return s, None


def make_key(key_parts: tuple[str, ...]) -> str:
    return "::".join(p.strip() for p in key_parts)


def split_key(key: str, n: int) -> tuple[str, ...]:
    parts = key.split("::", n - 1)
    if len(parts) < n:
        parts.extend([""] * (n - len(parts)))
    return tuple(parts)


def _iter_aaw_progress_files(work_items_dir: str) -> list[str]:
    if not work_items_dir or not os.path.isdir(work_items_dir):
        return []
    found = sorted(glob.glob(os.path.join(work_items_dir, "WI-*", "progress.yaml")))
    return [p for p in found if f"{os.sep}archive{os.sep}" not in p]


def read_yaml_rows(spec: RegisterSpec) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]], set[str]]:
    """Return (editable_rows, readonly_rows, known_work_item_ids)."""
    editable: dict[str, dict[str, str]] = {}
    readonly: dict[str, dict[str, str]] = {}
    known_wis: set[str] = set()

    if spec.kind == "aaw-deliverables":
        for p in _iter_aaw_progress_files(spec.work_items_dir or ""):
            with open(p, encoding="utf-8") as fh:
                doc = yaml.safe_load(fh) or {}
            if not isinstance(doc, dict):
                continue
            wi_id = str(doc.get("work_item_id") or os.path.basename(os.path.dirname(p))).strip()
            known_wis.add(wi_id)
            ctx = {
                "epic_title": to_cell(doc.get("title"), "str"),
                "planning_period": to_cell(doc.get("planning_period"), "str"),
                "ongoing": to_cell(bool(doc.get("ongoing")), "bool"),
            }
            for idx, d in enumerate(doc.get("deliverables") or []):
                if not isinstance(d, dict):
                    continue
                did = str(d.get("id") or f"{wi_id}-D{idx + 1}").strip()
                rk = make_key((wi_id, did))
                editable[rk] = {
                    col: to_cell(d.get(col), spec.col_type(col))
                    for col in spec.editable_columns
                }
                readonly[rk] = dict(ctx)
        return editable, readonly, known_wis

    # yaml-list
    if not spec.yaml_path or not os.path.isfile(spec.yaml_path):
        return editable, readonly, known_wis
    with open(spec.yaml_path, encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    if spec.list_key:
        rows_raw = (doc or {}).get(spec.list_key) or [] if isinstance(doc, dict) else []
    else:
        rows_raw = doc if isinstance(doc, list) else []

    for item in rows_raw:
        if not isinstance(item, dict):
            continue
        kparts = tuple(str(item.get(kc, "")).strip() for kc in spec.key_columns)
        if not any(kparts):
            continue
        rk = make_key(kparts)
        editable[rk] = {
            col: to_cell(item.get(col), spec.col_type(col))
            for col in spec.editable_columns
        }
        readonly[rk] = {
            col: to_cell(item.get(col), spec.col_type(col))
            for col in spec.readonly_columns
        }
    return editable, readonly, known_wis


def read_csv_rows(
    spec: RegisterSpec,
) -> tuple[dict[str, dict[str, str]] | None, dict[str, dict[str, str]], list[str]]:
    """Return (editable_rows_or_None_if_missing, readonly_rows, errors)."""
    if not os.path.isfile(spec.csv_path):
        return None, {}, []

    errors: list[str] = []
    editable: dict[str, dict[str, str]] = {}
    readonly: dict[str, dict[str, str]] = {}

    with open(spec.csv_path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            return {}, {}, [f"{spec.csv_path}: CSV has no header row"]
        clean_fields = [f.strip() for f in reader.fieldnames if f is not None]
        missing_keys = [kc for kc in spec.key_columns if kc not in clean_fields]
        if missing_keys:
            return {}, {}, [f"{spec.csv_path}: missing required key column(s): {', '.join(missing_keys)}"]

        for row_num, raw_row in enumerate(reader, start=2):
            row = {(k or "").strip(): (v or "").strip() for k, v in raw_row.items() if k is not None}
            if not any(row.values()):
                continue
            kparts = tuple(row.get(kc, "") for kc in spec.key_columns)
            if not all(kparts):
                errors.append(f"{spec.csv_path}:{row_num}: blank key column in {kparts!r}")
                continue
            rk = make_key(kparts)
            if rk in editable:
                errors.append(f"{spec.csv_path}:{row_num}: duplicate row key {rk!r}")
                continue
            ed: dict[str, str] = {}
            for col in spec.editable_columns:
                if col not in clean_fields:
                    continue
                val, err = from_cell(row.get(col, ""), spec.col_type(col), spec.enum_columns.get(col))
                if err:
                    errors.append(f"{spec.csv_path}:{row_num} ({rk}.{col}): {err}")
                    ed[col] = row.get(col, "")
                else:
                    ed[col] = to_cell(val, spec.col_type(col))
            editable[rk] = ed
            readonly[rk] = {col: row.get(col, "") for col in spec.readonly_columns if col in clean_fields}

    return editable, readonly, errors


def load_state(state_path: str) -> tuple[dict[str, Any], list[str]]:
    warnings: list[str] = []
    if not os.path.isfile(state_path):
        return {"schema_version": CURRENT_STATE_SCHEMA, "registers": {}}, warnings
    with open(state_path, encoding="utf-8") as fh:
        data = json.load(fh)
    sv = data.get("schema_version")
    if sv is None or (isinstance(sv, int) and sv < CURRENT_STATE_SCHEMA):
        warnings.append(
            f"{state_path} has schema_version {sv!r} (< {CURRENT_STATE_SCHEMA}); "
            "run 'export' or 'sync --apply' to refresh."
        )
    data.setdefault("registers", {})
    return data, warnings


def save_state(state_path: str, state: dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(state_path)), exist_ok=True)
    state["schema_version"] = CURRENT_STATE_SCHEMA
    with open(state_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(state, fh, indent=2, sort_keys=True)
        fh.write("\n")


def compute_diff(spec: RegisterSpec, baseline_rows: dict[str, dict[str, str]] | None) -> dict[str, Any]:
    """Compute a 3-way diff between baseline, YAML master and CSV projection."""
    yaml_rows, yaml_ro, known_wis = read_yaml_rows(spec)
    csv_rows, csv_ro, errors = read_csv_rows(spec)

    result: dict[str, Any] = {
        "register": spec.name,
        "kind": spec.kind,
        "csv_path": spec.csv_path,
        "csv_missing": csv_rows is None,
        "no_baseline": False,
        "errors": list(errors),
        "readonly_warnings": [],
        "yaml_only": [],      # [{key, col, baseline, yaml, csv}]
        "csv_only": [],       # [{key, col, baseline, yaml, csv}]
        "conflicts": [],      # [{key, col, baseline, yaml, csv}]
        "added_in_yaml": [],  # [key]
        "added_in_csv": [],   # [key]
        "removed_in_yaml": [],  # [key]
        "removed_in_csv": [],   # [key]
        "yaml_rows": yaml_rows,
        "yaml_ro": yaml_ro,
        "csv_rows": csv_rows or {},
    }

    if csv_rows is None:
        return result

    # Validate that any row added in CSV under aaw-deliverables targets an existing work item.
    if spec.kind == "aaw-deliverables":
        for rk in csv_rows:
            if rk not in yaml_rows:
                wi_id, _ = split_key(rk, 2)
                if wi_id not in known_wis:
                    result["errors"].append(
                        f"{spec.csv_path}: added deliverable {rk!r} references unknown work_item_id {wi_id!r}"
                    )

    # Detect edits to read-only context columns.
    for rk in sorted(set(yaml_ro) & set(csv_ro)):
        for col in spec.readonly_columns:
            if col in csv_ro[rk] and csv_ro[rk][col] != yaml_ro[rk].get(col, ""):
                result["readonly_warnings"].append(
                    {
                        "key": rk,
                        "col": col,
                        "yaml": yaml_ro[rk].get(col, ""),
                        "csv": csv_ro[rk][col],
                    }
                )

    all_keys = sorted(set(yaml_rows) | set(csv_rows) | set(baseline_rows or {}))

    if baseline_rows is None:
        # 2-way comparison: if identical, cleanly in sync; else report as no-baseline conflicts.
        any_diff = False
        for rk in all_keys:
            in_y = rk in yaml_rows
            in_c = rk in csv_rows
            if in_y and not in_c:
                any_diff = True
                result["conflicts"].append({"key": rk, "col": "<row>", "baseline": None, "yaml": "present", "csv": "missing"})
            elif in_c and not in_y:
                any_diff = True
                result["conflicts"].append({"key": rk, "col": "<row>", "baseline": None, "yaml": "missing", "csv": "present"})
            else:
                for col in spec.editable_columns:
                    if col not in csv_rows[rk]:
                        continue
                    yv = yaml_rows[rk].get(col, "")
                    cv = csv_rows[rk].get(col, "")
                    if yv != cv:
                        any_diff = True
                        result["conflicts"].append({"key": rk, "col": col, "baseline": None, "yaml": yv, "csv": cv})
        result["no_baseline"] = any_diff
        return result

    for rk in all_keys:
        in_y = rk in yaml_rows
        in_c = rk in csv_rows
        in_b = rk in baseline_rows

        if in_y and not in_c:
            if in_b:
                result["removed_in_csv"].append(rk)
            else:
                result["added_in_yaml"].append(rk)
            continue

        if in_c and not in_y:
            if in_b:
                result["removed_in_yaml"].append(rk)
            else:
                result["added_in_csv"].append(rk)
            continue

        if not in_y and not in_c:
            continue

        b_row = baseline_rows.get(rk, {})
        y_row = yaml_rows[rk]
        c_row = csv_rows[rk]
        for col in spec.editable_columns:
            if col not in c_row:
                continue
            bv = b_row.get(col, "")
            yv = y_row.get(col, "")
            cv = c_row.get(col, "")
            if yv == cv:
                continue
            if yv == bv and cv != bv:
                result["csv_only"].append({"key": rk, "col": col, "baseline": bv, "yaml": yv, "csv": cv})
            elif cv == bv and yv != bv:
                result["yaml_only"].append({"key": rk, "col": col, "baseline": bv, "yaml": yv, "csv": cv})
            else:
                result["conflicts"].append({"key": rk, "col": col, "baseline": bv, "yaml": yv, "csv": cv})

    return result


def has_drift(diff: dict[str, Any]) -> bool:
    return bool(
        diff["csv_missing"]
        or diff["yaml_only"]
        or diff["csv_only"]
        or diff["conflicts"]
        or diff["added_in_yaml"]
        or diff["added_in_csv"]
        or diff["removed_in_yaml"]
        or diff["removed_in_csv"]
    )


def write_csv_from_yaml(spec: RegisterSpec, bom: bool = False) -> dict[str, dict[str, str]]:
    """Export current YAML master to CSV and return the baseline snapshot."""
    yaml_rows, yaml_ro, _ = read_yaml_rows(spec)
    os.makedirs(os.path.dirname(os.path.abspath(spec.csv_path)), exist_ok=True)
    enc = "utf-8-sig" if bom else "utf-8"

    with open(spec.csv_path, "w", encoding=enc, newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(spec.all_columns), lineterminator="\n")
        writer.writeheader()
        for rk, ed in yaml_rows.items():
            kparts = split_key(rk, len(spec.key_columns))
            out: dict[str, str] = {}
            for kc, kv in zip(spec.key_columns, kparts):
                out[kc] = kv
            for col in spec.readonly_columns:
                out[col] = yaml_ro.get(rk, {}).get(col, "")
            for col in spec.editable_columns:
                out[col] = ed.get(col, "")
            writer.writerow(out)
    return yaml_rows


def _patch_record(record: dict[str, Any], updates: dict[str, str], spec: RegisterSpec) -> None:
    for col, raw in updates.items():
        val, err = from_cell(raw, spec.col_type(col), spec.enum_columns.get(col))
        if err:
            raise ValueError(f"Invalid value for {col}: {err}")
        if val is None or (isinstance(val, list) and not val):
            record.pop(col, None)
        else:
            record[col] = val


def apply_csv_changes_to_yaml(
    spec: RegisterSpec,
    diff: dict[str, Any],
    *,
    prefer: str | None = None,
    allow_delete: bool = False,
) -> list[str]:
    """Patch validated CSV edits into YAML master files, preserving untouched fields.

    Returns list of touched YAML file paths.
    """
    cell_patches: dict[str, dict[str, str]] = {}
    for ch in diff["csv_only"]:
        cell_patches.setdefault(ch["key"], {})[ch["col"]] = ch["csv"]

    added_keys = list(diff["added_in_csv"])
    deleted_keys = list(diff["removed_in_csv"]) if allow_delete else []

    if prefer == "csv":
        for c in diff["conflicts"]:
            if c["col"] == "<row>":
                if c["yaml"] == "missing" and c["csv"] == "present":
                    if c["key"] not in added_keys:
                        added_keys.append(c["key"])
                elif c["yaml"] == "present" and c["csv"] == "missing" and allow_delete:
                    if c["key"] not in deleted_keys:
                        deleted_keys.append(c["key"])
            else:
                cell_patches.setdefault(c["key"], {})[c["col"]] = c["csv"]

    if not cell_patches and not added_keys and not deleted_keys:
        return []

    touched: list[str] = []

    if spec.kind == "aaw-deliverables":
        by_wi: dict[str, str] = {}
        for p in _iter_aaw_progress_files(spec.work_items_dir or ""):
            with open(p, encoding="utf-8") as fh:
                doc = yaml.safe_load(fh) or {}
            wi_id = str(doc.get("work_item_id") or os.path.basename(os.path.dirname(p))).strip()
            by_wi[wi_id] = p

        # Group mutations by work item.
        wi_targets: set[str] = set()
        for rk in set(cell_patches) | set(added_keys) | set(deleted_keys):
            wi_id, _ = split_key(rk, 2)
            wi_targets.add(wi_id)

        for wi_id in sorted(wi_targets):
            p = by_wi.get(wi_id)
            if not p:
                raise ValueError(f"Unknown work_item_id {wi_id!r}")
            with open(p, encoding="utf-8") as fh:
                doc = yaml.safe_load(fh) or {}
            deliverables = doc.get("deliverables")
            if deliverables is None:
                deliverables = []
                doc["deliverables"] = deliverables

            # Delete first if explicitly allowed.
            if deleted_keys:
                del_dids = {split_key(rk, 2)[1] for rk in deleted_keys if split_key(rk, 2)[0] == wi_id}
                if del_dids:
                    doc["deliverables"] = [
                        d for idx, d in enumerate(deliverables)
                        if str((d or {}).get("id") or f"{wi_id}-D{idx + 1}").strip() not in del_dids
                    ]
                    deliverables = doc["deliverables"]

            # Patch existing deliverables in place.
            for idx, d in enumerate(deliverables):
                if not isinstance(d, dict):
                    continue
                did = str(d.get("id") or f"{wi_id}-D{idx + 1}").strip()
                rk = make_key((wi_id, did))
                if rk in cell_patches:
                    _patch_record(d, cell_patches[rk], spec)

            # Append added deliverables from CSV.
            for rk in added_keys:
                w, did = split_key(rk, 2)
                if w != wi_id:
                    continue
                new_d: dict[str, Any] = {"id": did}
                _patch_record(new_d, diff["csv_rows"][rk], spec)
                deliverables.append(new_d)

            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                yaml.safe_dump(doc, fh, sort_keys=False, allow_unicode=True)
            touched.append(p)
        return touched

    # yaml-list
    if not spec.yaml_path or not os.path.isfile(spec.yaml_path):
        raise ValueError(f"YAML master does not exist: {spec.yaml_path}")
    with open(spec.yaml_path, encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)

    if spec.list_key:
        if not isinstance(doc, dict):
            raise ValueError(f"{spec.yaml_path}: expected YAML mapping for list_key {spec.list_key!r}")
        rows = doc.setdefault(spec.list_key, [])
    else:
        if doc is None:
            doc = []
        if not isinstance(doc, list):
            raise ValueError(f"{spec.yaml_path}: expected top-level YAML list")
        rows = doc

    if deleted_keys:
        del_set = set(deleted_keys)
        new_rows = []
        for item in rows:
            if isinstance(item, dict):
                rk = make_key(tuple(str(item.get(kc, "")).strip() for kc in spec.key_columns))
                if rk in del_set:
                    continue
            new_rows.append(item)
        if spec.list_key:
            doc[spec.list_key] = new_rows
            rows = doc[spec.list_key]
        else:
            doc = new_rows
            rows = doc

    for item in rows:
        if not isinstance(item, dict):
            continue
        rk = make_key(tuple(str(item.get(kc, "")).strip() for kc in spec.key_columns))
        if rk in cell_patches:
            _patch_record(item, cell_patches[rk], spec)

    for rk in added_keys:
        kparts = split_key(rk, len(spec.key_columns))
        new_item: dict[str, Any] = {kc: kv for kc, kv in zip(spec.key_columns, kparts)}
        _patch_record(new_item, diff["csv_rows"][rk], spec)
        rows.append(new_item)

    with open(spec.yaml_path, "w", encoding="utf-8", newline="\n") as fh:
        yaml.safe_dump(doc, fh, sort_keys=False, allow_unicode=True)
    touched.append(spec.yaml_path)
    return touched
