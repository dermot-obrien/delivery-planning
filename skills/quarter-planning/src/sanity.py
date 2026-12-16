# SPDX-FileCopyrightText: 2026 Dermot O'Brien
# SPDX-License-Identifier: Apache-2.0
"""Fluid, AAW-native deliverables backlog and capacity sanity check.

Reads AAW work items directly from work_items_path (configured in .aaw-config.yaml or
defaulting to ./change/work-items/), optionally sizes untyped/typed deliverables via
deliverables_register, and compares committed and proposed deliverables against an
inputs-only capacity.yaml file.

Advisory by default (exit 0) so planning stays conversational and fluid; pass strict=True
to fail when committed deliverables exceed net capacity or remain unsized.
"""
from __future__ import annotations

import csv
import glob
import io
import json
import os
import re

import yaml

from report import signed, table

CURRENT_CAPACITY_SCHEMA = 2
CURRENT_WORK_SCHEMA = 4


def _expand(raw, root, tenant):
    p = str(raw)
    if p == "~" or p.startswith("~/") or p.startswith("~\\"):
        p = os.path.expanduser(p)
    p = p.replace("{tenant}", tenant).replace("{repo}", os.path.basename(os.path.abspath(root)))
    return os.path.normpath(os.path.join(root, p)) if not os.path.isabs(p) else os.path.normpath(p)


def load_aaw_config(ws):
    """Read optional .aaw-config.yaml at workspace root, falling back to AAW defaults."""
    cfg_path = os.path.join(ws, ".aaw-config.yaml")
    cfg = {}
    if os.path.isfile(cfg_path):
        with io.open(cfg_path, encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh) or {}
    tenant = str(cfg.get("tenant") or "local")
    items_dir = _expand(cfg.get("work_items_path") or "./change/work-items/", ws, tenant)
    planning_dir = _expand(cfg.get("planning_path") or "./change/planning/", ws, tenant)
    reg_cfg = cfg.get("deliverables_register")
    reg_path = None
    reg_id_col = "id"
    reg_pts_col = "base_story_points"
    if isinstance(reg_cfg, str) and reg_cfg.strip():
        reg_path = _expand(reg_cfg.strip(), ws, tenant)
    elif isinstance(reg_cfg, dict) and reg_cfg.get("path"):
        reg_path = _expand(reg_cfg["path"], ws, tenant)
        reg_id_col = reg_cfg.get("id_column") or "id"
        cols = reg_cfg.get("columns") or {}
        reg_pts_col = cols.get("points") or "base_story_points"
    backlog_cfg = cfg.get("deliverables_backlog")
    backlog_path = _expand(backlog_cfg.strip(), ws, tenant) if isinstance(backlog_cfg, str) and backlog_cfg.strip() else None
    if not backlog_path:
        for rel in (os.path.join("change", "deliverables.yaml"), "deliverables.yaml"):
            cand = os.path.join(ws, rel)
            if os.path.isfile(cand):
                backlog_path = cand
                break
    return {
        "config_file": cfg_path if os.path.isfile(cfg_path) else None,
        "work_items_dir": items_dir,
        "planning_dir": planning_dir,
        "backlog_path": backlog_path,
        "register_path": reg_path,
        "register_id_col": reg_id_col,
        "register_points_col": reg_pts_col,
    }


def load_optional_register(cfg):
    """Return {type_id: points_float} from CSV or YAML register when configured and present."""
    path = cfg.get("register_path")
    if not path or not os.path.isfile(path):
        return {}
    id_col = cfg["register_id_col"]
    pts_col = cfg["register_points_col"]
    out = {}
    if path.lower().endswith((".yaml", ".yml")):
        with io.open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or []
        rows = data if isinstance(data, list) else next((v for v in data.values() if isinstance(v, list)), [])
        for r in rows:
            if not isinstance(r, dict):
                continue
            tid = str(r.get(id_col) or "").strip()
            pts = r.get(pts_col, r.get("base_story_points", r.get("points")))
            if tid and pts is not None and str(pts).strip() != "":
                try:
                    out[tid] = float(pts)
                except ValueError:
                    pass
    else:
        with io.open(path, encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                tid = (r.get(id_col) or "").strip()
                raw_pts = (r.get(pts_col) or r.get("base_story_points") or r.get("points") or "").strip()
                if tid and raw_pts:
                    try:
                        out[tid] = float(raw_pts)
                    except ValueError:
                        pass
    return out


def find_capacity_file(cfg, ws, quarter, explicit=None):
    """Locate capacity.yaml: explicit path, planning/<quarter>/capacity.yaml, or root."""
    if explicit:
        p = explicit if os.path.isabs(explicit) else os.path.join(ws, explicit)
        return p if os.path.isfile(p) else None
    candidates = []
    if quarter:
        slug = re.sub(r"[^a-z0-9]+", "-", quarter.lower()).strip("-")
        candidates.extend([
            os.path.join(cfg["planning_dir"], quarter, "capacity.yaml"),
            os.path.join(cfg["planning_dir"], slug, "capacity.yaml"),
            os.path.join(cfg["planning_dir"], f"{slug}-capacity.yaml"),
        ])
    candidates.extend([
        os.path.join(cfg["planning_dir"], "capacity.yaml"),
        os.path.join(ws, "capacity.yaml"),
    ])
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


def compute_capacity(cap_doc):
    """Derive team capacity purely from inputs; no derived totals required in the file."""
    working_days = float(cap_doc.get("working_days", 60))
    usable = float(cap_doc.get("usable_fraction", 0.7))
    days_per_pt = float(cap_doc.get("person_days_per_point", 1.0))
    absence = float(cap_doc.get("expected_absence_days", 0.0))
    reserve_pct = float(cap_doc.get("ad_hoc_reserve_pct", 0.0))

    people = []
    for member in cap_doc.get("team") or []:
        name = str(member.get("name") or member.get("id") or "unnamed")
        mid = str(member.get("id") or name.lower().replace(" ", "-"))
        alloc = float(member.get("allocation_pct", 100.0))
        leave = float(member.get("leave_days", 0.0))
        eff_days = max(0.0, working_days - leave - absence)
        available = eff_days * (alloc / 100.0) * usable / days_per_pt if days_per_pt > 0 else 0.0
        people.append({
            "id": mid,
            "name": name,
            "allocation_pct": alloc,
            "leave_days": leave,
            "available_points": available,
        })
    gross = sum(p["available_points"] for p in people)
    reserve = gross * (reserve_pct / 100.0)
    net = max(0.0, gross - reserve)
    return {
        "schema_version": int(cap_doc.get("schema_version") or 1),
        "quarter": cap_doc.get("quarter"),
        "working_days": working_days,
        "usable_fraction": usable,
        "person_days_per_point": days_per_pt,
        "expected_absence_days": absence,
        "ad_hoc_reserve_pct": reserve_pct,
        "gross_points": gross,
        "reserve_points": reserve,
        "net_points": net,
        "people": people,
    }


def deliverable_size(d, reg_points):
    """Resolve deliverable points: inline points -> optional register -> None (unsized)."""
    pts = d.get("points")
    if pts is not None and str(pts).strip() != "":
        try:
            return float(pts), "inline"
        except (TypeError, ValueError):
            pass
    dtype = d.get("type") or d.get("deliverable_id")
    if dtype and str(dtype).strip() in reg_points:
        return reg_points[str(dtype).strip()], f"register:{dtype}"
    return None, "unsized"


def scan_work_items(items_dir, quarter=None, include_done=False):
    """Load AAW WI-*/progress.yaml files and group into quarter epics, ongoing and ad hoc."""
    quarter_epics = []
    ongoing_epics = []
    ad_hoc_items = []
    notes = []
    if not os.path.isdir(items_dir):
        return quarter_epics, ongoing_epics, ad_hoc_items, notes

    q_norm = quarter.strip().lower() if quarter else None
    for path in sorted(glob.glob(os.path.join(items_dir, "*", "progress.yaml"))):
        folder = os.path.basename(os.path.dirname(path))
        if folder.lower() == "archive":
            continue
        with io.open(path, encoding="utf-8") as fh:
            doc = yaml.safe_load(fh) or {}
        if not isinstance(doc, dict) or not doc.get("work_item_id"):
            continue
        status = str(doc.get("status") or "planning").lower()
        if not include_done and status in ("done", "abandoned"):
            continue
        sv = int(doc.get("schema_version") or 1)
        if sv < CURRENT_WORK_SCHEMA:
            notes.append(f"{doc['work_item_id']}: schema_version {sv} (< {CURRENT_WORK_SCHEMA}); "
                         "read safely; /work progress will offer an upgrade.")
        period = doc.get("planning_period")
        p_norm = str(period).strip().lower() if period else None
        is_ongoing = bool(doc.get("ongoing"))
        record = {
            "id": str(doc["work_item_id"]),
            "title": str(doc.get("title") or ""),
            "status": status,
            "level": doc.get("work_item_level") or "epic",
            "ongoing": is_ongoing,
            "planning_period": period,
            "approval": str(doc.get("approval") or "draft"),
            "related_work_item_ids": list(doc.get("related_work_item_ids") or []),
            "deliverables": list(doc.get("deliverables") or []),
            "path": path,
        }
        if q_norm:
            if p_norm == q_norm:
                quarter_epics.append(record)
            elif is_ongoing:
                ongoing_epics.append(record)
            elif p_norm is None:
                ad_hoc_items.append(record)
        else:
            if is_ongoing:
                ongoing_epics.append(record)
            elif p_norm:
                quarter_epics.append(record)
            else:
                ad_hoc_items.append(record)
    return quarter_epics, ongoing_epics, ad_hoc_items, notes


def load_deliverables_backlog(cfg):
    """Read optional context-scoped deliverables.yaml backlog (delivery-ontology DeliverablesBacklog)."""
    path = cfg.get("backlog_path")
    if not path or not os.path.isfile(path):
        return None
    with io.open(path, encoding="utf-8") as fh:
        doc = yaml.safe_load(fh) or {}
    if not isinstance(doc, dict):
        return None
    return {
        "path": path,
        "context": doc.get("context"),
        "schema_version": int(doc.get("schema_version") or 1),
        "deliverables": [d for d in (doc.get("deliverables") or []) if isinstance(d, dict)],
    }


def merge_backlog_deliverables(backlog, quarter_epics, ongoing_epics, ad_hoc_items, quarter=None):
    """Attach deliverables from deliverables.yaml to their epics and collect unassigned quarter items."""
    if not backlog:
        return
    q_norm = quarter.strip().lower() if quarter else None
    by_epic = {}
    for group in (quarter_epics, ongoing_epics, ad_hoc_items):
        for item in group:
            by_epic[item["id"]] = item

    unassigned = []
    for d in backlog["deliverables"]:
        did = str(d.get("id") or "").strip()
        epic_id = str(d.get("epic_id") or "").strip() or None
        d_period = d.get("planning_period")
        dp_norm = str(d_period).strip().lower() if d_period else None

        if q_norm:
            if dp_norm is not None and dp_norm != q_norm:
                continue
            if dp_norm is None and epic_id and epic_id not in by_epic:
                continue
            if dp_norm is None and not epic_id:
                continue

        if epic_id and epic_id in by_epic:
            target = by_epic[epic_id]
            existing_ids = {str(x.get("id") or "").strip() for x in target["deliverables"]}
            if did not in existing_ids:
                target["deliverables"].append(d)
        elif epic_id:
            # Deliverable points at an epic not yet in the active scan (e.g. quarter-filtered backlog move).
            rec = {
                "id": epic_id,
                "title": "(from deliverables.yaml)",
                "status": "planning",
                "level": "epic",
                "ongoing": False,
                "planning_period": d_period,
                "approval": str(d.get("approval") or "draft"),
                "related_work_item_ids": [],
                "deliverables": [d],
                "path": backlog["path"],
            }
            by_epic[epic_id] = rec
            quarter_epics.append(rec)
        else:
            unassigned.append(d)

    if unassigned:
        quarter_epics.append({
            "id": "BACKLOG",
            "title": "Unassigned backlog deliverables",
            "status": "planning",
            "level": "epic",
            "ongoing": False,
            "planning_period": quarter,
            "approval": "draft",
            "related_work_item_ids": [],
            "deliverables": unassigned,
            "path": backlog["path"],
        })


def run_sanity(ws, quarter=None, capacity_path=None, strict=False, as_json=False,
               include_done=False):
    """Run the fluid deliverables-vs-capacity sanity check and print a supportive report."""
    cfg = load_aaw_config(ws)
    reg_points = load_optional_register(cfg)
    backlog = load_deliverables_backlog(cfg)
    cap_file = find_capacity_file(cfg, ws, quarter, explicit=capacity_path)
    cap_summary = None
    notes = []
    if cap_file:
        with io.open(cap_file, encoding="utf-8") as fh:
            cap_doc = yaml.safe_load(fh) or {}
        if not quarter and cap_doc.get("quarter"):
            quarter = str(cap_doc["quarter"])
        cap_summary = compute_capacity(cap_doc)
        if cap_summary["schema_version"] < CURRENT_CAPACITY_SCHEMA:
            notes.append(f"{os.path.relpath(cap_file, ws)}: schema_version "
                         f"{cap_summary['schema_version']} (< {CURRENT_CAPACITY_SCHEMA}); "
                         "read references/migrate.md to upgrade.")

    quarter_epics, ongoing_epics, ad_hoc_items, scan_notes = scan_work_items(
        cfg["work_items_dir"], quarter=quarter, include_done=include_done
    )
    notes.extend(scan_notes)
    merge_backlog_deliverables(backlog, quarter_epics, ongoing_epics, ad_hoc_items, quarter=quarter)

    committed_pts = 0.0
    proposed_pts = 0.0
    ongoing_pts = 0.0
    ad_hoc_pts = 0.0
    unsized = []
    owner_load = {}
    epic_rows = []
    deliverable_rows = []

    def tally(item, bucket):
        nonlocal committed_pts, proposed_pts, ongoing_pts, ad_hoc_pts
        c_pts = 0.0
        p_pts = 0.0
        u_cnt = 0
        for d in item["deliverables"]:
            if not include_done and str(d.get("state") or "") == "accepted":
                continue
            pts, src = deliverable_size(d, reg_points)
            appr = str(d.get("approval") or item["approval"] or "draft").lower()
            is_committed = (appr == "approved")
            owner = d.get("owner") or d.get("owner_stakeholder_id")
            if pts is None:
                u_cnt += 1
                unsized.append({
                    "epic": item["id"],
                    "id": d.get("id") or "?",
                    "name": d.get("name") or "",
                    "committed": is_committed,
                })
            else:
                if bucket == "quarter":
                    if is_committed:
                        committed_pts += pts
                        c_pts += pts
                    else:
                        proposed_pts += pts
                        p_pts += pts
                elif bucket == "ongoing":
                    ongoing_pts += pts
                    c_pts += pts if is_committed else 0.0
                    p_pts += 0.0 if is_committed else pts
                else:
                    ad_hoc_pts += pts
                    c_pts += pts if is_committed else 0.0
                    p_pts += 0.0 if is_committed else pts
                if owner:
                    key = str(owner).strip()
                    owner_load[key] = owner_load.get(key, 0.0) + pts
            deliverable_rows.append({
                "epic": item["id"],
                "bucket": bucket,
                "id": d.get("id") or "?",
                "name": d.get("name") or "",
                "state": d.get("state") or "planned",
                "approval": appr,
                "owner": owner or "",
                "points": pts,
                "size_source": src,
            })
        epic_rows.append({
            "id": item["id"],
            "title": item["title"],
            "bucket": bucket,
            "status": item["status"],
            "count": len([d for d in item["deliverables"]
                          if include_done or str(d.get("state") or "") != "accepted"]),
            "committed": c_pts,
            "proposed": p_pts,
            "unsized": u_cnt,
            "related": item["related_work_item_ids"],
        })

    for item in quarter_epics:
        tally(item, "quarter")
    for item in ongoing_epics:
        tally(item, "ongoing")
    for item in ad_hoc_items:
        tally(item, "ad_hoc")

    total_quarter_demand = committed_pts + proposed_pts
    total_all_demand = total_quarter_demand + ongoing_pts + ad_hoc_pts
    strict_failures = []
    if strict:
        if cap_summary and committed_pts > cap_summary["net_points"] + 0.05:
            strict_failures.append(
                f"committed deliverables ({committed_pts:.1f} pts) exceed net capacity "
                f"({cap_summary['net_points']:.1f} pts)"
            )
        committed_unsized = [u["id"] for u in unsized if u["committed"]]
        if committed_unsized:
            strict_failures.append(
                f"committed deliverables are unsized: {', '.join(committed_unsized)}"
            )

    result = {
        "quarter": quarter or "all",
        "work_items_dir": cfg["work_items_dir"],
        "deliverables_backlog": backlog["path"] if backlog else None,
        "context": backlog["context"] if backlog else None,
        "capacity_file": cap_file,
        "capacity": cap_summary,
        "totals": {
            "committed_points": round(committed_pts, 2),
            "proposed_points": round(proposed_pts, 2),
            "ongoing_points": round(ongoing_pts, 2),
            "ad_hoc_points": round(ad_hoc_pts, 2),
            "total_quarter_points": round(total_quarter_demand, 2),
            "total_all_points": round(total_all_demand, 2),
        },
        "epics": epic_rows,
        "deliverables": deliverable_rows,
        "unsized": unsized,
        "owner_load": {k: round(v, 2) for k, v in sorted(owner_load.items())},
        "notes": notes,
        "strict_failures": strict_failures,
    }

    if as_json:
        print(json.dumps(result, indent=2))
        return 1 if strict_failures else 0

    label = quarter or "all active work items"
    print(f"DELIVERY CAPACITY SANITY CHECK: {label}")
    print(f"Work items: {cfg['work_items_dir']}")
    if cfg["register_path"]:
        print(f"Register:   {cfg['register_path']} ({len(reg_points)} sized types)")
    print()

    if cap_summary:
        print("1. AVAILABLE CAPACITY")
        p_rows = [
            [p["name"], f"{p['allocation_pct']:.0f}%", f"{p['leave_days']:.1f}d",
             f"{p['available_points']:.1f}"]
            for p in cap_summary["people"]
        ]
        print(table(
            ["person", "alloc", "leave", "available pts"],
            p_rows,
            ["gross team capacity", "", "", f"{cap_summary['gross_points']:.1f}"],
        ))
        print(f"  Basis: {cap_summary['working_days']:.0f} working days, "
              f"{cap_summary['usable_fraction']:.2f} focus factor, "
              f"{cap_summary['person_days_per_point']:.1f} person-days/pt"
              + (f", {cap_summary['expected_absence_days']:.1f}d absence"
                 if cap_summary["expected_absence_days"] else ""))
        if cap_summary["ad_hoc_reserve_pct"] > 0:
            print(f"  Less {cap_summary['ad_hoc_reserve_pct']:.0f}% ad hoc / ongoing reserve "
                  f"(-{cap_summary['reserve_points']:.1f} pts) -> "
                  f"{cap_summary['net_points']:.1f} pts net commitment capacity.")
        else:
            print(f"  Net commitment capacity: {cap_summary['net_points']:.1f} pts.")
    else:
        print("1. AVAILABLE CAPACITY")
        print("  No capacity.yaml found. Showing deliverables backlog only; add capacity.yaml "
              "to check commitment against team capacity.")

    print("\n2. DELIVERABLES BACKLOG BY WORK ITEM")
    if epic_rows:
        t_rows = []
        for r in epic_rows:
            tag = r["bucket"]
            if r["related"]:
                tag = f"{tag} ({','.join(r['related'])})"
            t_rows.append([
                r["id"], r["title"][:38], tag, str(r["count"]),
                f"{r['committed']:.1f}", f"{r['proposed']:.1f}",
                str(r["unsized"]) if r["unsized"] else "-",
            ])
        print(table(
            ["work item", "title", "type", "delivs", "committed", "proposed", "unsized"],
            t_rows,
            ["total (quarter)", "", "", "", f"{committed_pts:.1f}", f"{proposed_pts:.1f}",
             str(len(unsized))],
        ))
        if ongoing_pts or ad_hoc_pts:
            print(f"  Plus ongoing epics: {ongoing_pts:.1f} pts; ad hoc / cross-epic items: "
                  f"{ad_hoc_pts:.1f} pts.")
    else:
        print("  No matching work items found.")

    if owner_load:
        print("\n3. LOAD BY OWNER (WHERE ASSIGNED)")
        cap_by_key = {}
        if cap_summary:
            for p in cap_summary["people"]:
                cap_by_key[p["id"].lower()] = p["available_points"]
                cap_by_key[p["name"].lower()] = p["available_points"]
        o_rows = []
        for owner, pts in sorted(owner_load.items(), key=lambda x: -x[1]):
            avail = cap_by_key.get(owner.lower())
            o_rows.append([
                owner,
                f"{avail:.1f}" if avail is not None else "n/a",
                f"{pts:.1f}",
                signed(avail - pts) if avail is not None else "n/a",
            ])
        print(table(["owner", "available", "assigned load", "headroom"], o_rows))

    print("\n4. COMMITMENT SANITY CHECK")
    if cap_summary:
        net = cap_summary["net_points"]
        c_headroom = net - committed_pts
        all_headroom = net - total_quarter_demand
        print(f"  Net capacity:          {net:.1f} pts")
        print(f"  Committed (approved):  {committed_pts:.1f} pts ({signed(c_headroom)} pts "
              f"{'headroom' if c_headroom >= 0 else 'OVER'})")
        print(f"  If all proposed added: {total_quarter_demand:.1f} pts ({signed(all_headroom)} pts "
              f"{'headroom' if all_headroom >= 0 else 'OVER'})")
        if c_headroom < -0.05:
            print("  Guidance: committed scope exceeds net capacity. Move lower-priority "
                  "deliverables back to approval: draft or next quarter before committing.")
        elif all_headroom < -0.05:
            print("  Guidance: current commitments fit, but committing all proposed deliverables "
                  f"would exceed capacity by {-all_headroom:.1f} pts.")
        else:
            print("  Guidance: committed and proposed deliverables fit within net capacity.")
    if unsized:
        print(f"  Unsized deliverables ({len(unsized)}): "
              + ", ".join(f"{u['id']} ({u['epic']})" for u in unsized))
    for note in notes:
        print(f"  Note: {note}")
    if strict_failures:
        print()
        for fmsg in strict_failures:
            print(f"  STRICT FAIL: {fmsg}")
        return 1
    return 0
