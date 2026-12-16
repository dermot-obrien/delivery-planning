# SPDX-FileCopyrightText: 2026 Dermot O'Brien
# SPDX-License-Identifier: Apache-2.0
"""Tests for the register-sync skill (YAML-master <-> CSV three-way sync)."""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

import yaml

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILL = os.path.join(REPO, "skills", "register-sync")
SYNC = os.path.join(SKILL, "bin", "sync.py")
CHECK = os.path.join(SKILL, "bin", "check.py")


class RegisterSyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = self.tmp.name
        self._write(
            ".aaw-config.yaml",
            "work_items_path: ./change/work-items\n",
        )
        self._write(
            "change/work-items/WI-001-identity/progress.yaml",
            """schema_version: 4
work_item_id: WI-001
title: Identity Platform
planning_period: Q2-FY27
ongoing: false
deliverables:
  - id: WI-001-D1
    name: Federation baseline
    type: DLV-SPEC
    owner: alex
    points: 8
    state: drafted
    approval: approved
    approver: secops-lead
    depends_on:
      - WI-000-D1
    evidence: docs/fed.md
activities:
  - id: ACT-01
    name: Draft spec
    status: completed
blockers:
  - id: WI-001-B1
    summary: Waiting on sandbox
""",
        )
        self._write(
            "capacity.yaml",
            """schema_version: 2
quarter: Q2-FY27
working_days: 60
usable_fraction: 0.75
person_days_per_point: 1.5
ad_hoc_reserve_pct: 20
team:
  - member: alex
    role: Principal Architect
    available_days: 40
    leave_days: 5
    allocation_pct: 100
    points_per_day: 0.5
    notes: Core lead
""",
        )

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, rel: str, content: str) -> str:
        p = os.path.join(self.ws, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        return p

    def _run(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, SYNC, *args],
            cwd=self.ws,
            capture_output=True,
            text=True,
        )

    def test_export_status_and_excel_roundtrip_preserves_nested_yaml(self):
        r = self._run("export", "--bom")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r_st = self._run("status")
        self.assertEqual(r_st.returncode, 0, r_st.stdout + r_st.stderr)
        self.assertIn("IN SYNC", r_st.stdout)

        # Simulate Excel editing deliverables.csv (points 8 -> 12, state -> in_review, adding a new deliverable).
        d_csv = os.path.join(self.ws, "change", "registers", "deliverables.csv")
        with open(d_csv, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
            fieldnames = list(rows[0].keys())
        rows[0]["points"] = "12.0"
        rows[0]["state"] = "in_review"
        rows[0]["depends_on"] = "WI-000-D1; WI-000-D2"
        rows.append(
            {
                "work_item_id": "WI-001",
                "deliverable_id": "WI-001-D2",
                "epic_title": "Identity Platform",
                "planning_period": "Q2-FY27",
                "ongoing": "false",
                "name": "Token policy",
                "type": "",
                "owner": "sam",
                "points": "5",
                "state": "planned",
                "approval": "draft",
                "approver": "",
                "depends_on": "WI-001-D1",
            }
        )
        with open(d_csv, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\r\n")
            w.writeheader()
            w.writerows(rows)

        # Export must refuse to overwrite unsynced Excel edits without --force.
        r_exp_block = self._run("export")
        self.assertEqual(r_exp_block.returncode, 2)

        # Status detects CSV -> YAML drift.
        r_st2 = self._run("status")
        self.assertEqual(r_st2.returncode, 1)
        self.assertIn("CSV -> YAML", r_st2.stdout)
        self.assertIn("WI-001::WI-001-D2", r_st2.stdout)

        # Apply bidirectional sync.
        r_sync = self._run("sync", "--apply")
        self.assertEqual(r_sync.returncode, 0, r_sync.stdout + r_sync.stderr)

        # Verify YAML updated AND untouched nested fields preserved.
        wi_path = os.path.join(self.ws, "change", "work-items", "WI-001-identity", "progress.yaml")
        with open(wi_path, encoding="utf-8") as fh:
            doc = yaml.safe_load(fh)
        self.assertEqual(doc["deliverables"][0]["points"], 12)
        self.assertEqual(doc["deliverables"][0]["state"], "in_review")
        self.assertEqual(doc["deliverables"][0]["depends_on"], ["WI-000-D1", "WI-000-D2"])
        self.assertEqual(doc["deliverables"][0]["evidence"], "docs/fed.md")
        self.assertEqual(len(doc["deliverables"]), 2)
        self.assertEqual(doc["deliverables"][1]["id"], "WI-001-D2")
        self.assertEqual(doc["activities"][0]["id"], "ACT-01")
        self.assertEqual(doc["blockers"][0]["id"], "WI-001-B1")

        # Status is cleanly back IN SYNC.
        r_st3 = self._run("status")
        self.assertEqual(r_st3.returncode, 0, r_st3.stdout + r_st3.stderr)

    def test_three_way_merge_and_conflict_handling(self):
        self.assertEqual(self._run("export").returncode, 0)

        # Edit owner in YAML AND points in CSV (different columns -> clean merge).
        wi_path = os.path.join(self.ws, "change", "work-items", "WI-001-identity", "progress.yaml")
        with open(wi_path, encoding="utf-8") as fh:
            doc = yaml.safe_load(fh)
        doc["deliverables"][0]["owner"] = "jordan"
        with open(wi_path, "w", encoding="utf-8", newline="\n") as fh:
            yaml.safe_dump(doc, fh, sort_keys=False)

        d_csv = os.path.join(self.ws, "change", "registers", "deliverables.csv")
        with open(d_csv, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
            fieldnames = list(rows[0].keys())
        rows[0]["points"] = "13"
        with open(d_csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

        r_sync = self._run("sync", "--apply", "--register", "deliverables")
        self.assertEqual(r_sync.returncode, 0, r_sync.stdout + r_sync.stderr)

        with open(wi_path, encoding="utf-8") as fh:
            doc2 = yaml.safe_load(fh)
        self.assertEqual(doc2["deliverables"][0]["owner"], "jordan")
        self.assertEqual(doc2["deliverables"][0]["points"], 13)

        # Now create a true conflict: both sides change 'points' differently.
        doc2["deliverables"][0]["points"] = 15
        with open(wi_path, "w", encoding="utf-8", newline="\n") as fh:
            yaml.safe_dump(doc2, fh, sort_keys=False)

        with open(d_csv, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        rows[0]["points"] = "21"
        with open(d_csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

        r_conf = self._run("sync", "--apply", "--register", "deliverables")
        self.assertEqual(r_conf.returncode, 2)
        self.assertIn("CONFLICT", r_conf.stdout)

        # Resolve explicitly in favour of YAML master.
        r_res = self._run("sync", "--apply", "--register", "deliverables", "--prefer", "yaml")
        self.assertEqual(r_res.returncode, 0, r_res.stdout + r_res.stderr)
        with open(d_csv, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(rows[0]["points"], "15")

    def test_invalid_enum_aborts_before_touching_yaml_and_deletion_requires_flag(self):
        self.assertEqual(self._run("export").returncode, 0)

        d_csv = os.path.join(self.ws, "change", "registers", "deliverables.csv")
        with open(d_csv, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
            fieldnames = list(rows[0].keys())
        rows[0]["state"] = "shipped_typo"
        with open(d_csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

        r_bad = self._run("sync", "--apply", "--register", "deliverables")
        self.assertEqual(r_bad.returncode, 2)
        self.assertIn("ERROR:", r_bad.stdout)

        # Removing a row in CSV does not delete YAML unless --allow-delete is passed.
        with open(d_csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
            w.writeheader()
        r_keep = self._run("sync", "--apply", "--register", "deliverables")
        self.assertEqual(r_keep.returncode, 0)
        with open(d_csv, encoding="utf-8-sig", newline="") as fh:
            restored = list(csv.DictReader(fh))
        self.assertEqual(len(restored), 1)

    def test_capacity_yaml_preserves_top_level_fields_and_custom_register(self):
        self._write(
            "planning/products.yaml",
            """products:
  - id: PROD-1
    name: Identity API
    active: true
    tags: [core, security]
    extra_meta: keep-me
""",
        )
        self._write(
            ".register-sync.yaml",
            """schema_version: 1
state_file: change/registers/.sync-state.json
registers:
  - name: capacity
    preset: capacity-team
    yaml: capacity.yaml
    csv: change/registers/capacity.csv
  - name: products
    kind: yaml-list
    yaml: planning/products.yaml
    list_key: products
    key: id
    columns: [name, active, tags]
    bool_columns: [active]
    list_columns: [tags]
    csv: change/registers/products.csv
""",
        )
        self.assertEqual(self._run("export").returncode, 0)

        # Edit capacity.csv leave_days 5 -> 8 and products.csv active TRUE -> FALSE.
        c_csv = os.path.join(self.ws, "change", "registers", "capacity.csv")
        with open(c_csv, encoding="utf-8-sig", newline="") as fh:
            c_rows = list(csv.DictReader(fh))
            c_fields = list(c_rows[0].keys())
        c_rows[0]["leave_days"] = "8"
        with open(c_csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=c_fields, lineterminator="\n")
            w.writeheader()
            w.writerows(c_rows)

        p_csv = os.path.join(self.ws, "change", "registers", "products.csv")
        with open(p_csv, encoding="utf-8-sig", newline="") as fh:
            p_rows = list(csv.DictReader(fh))
            p_fields = list(p_rows[0].keys())
        p_rows[0]["active"] = "FALSE"
        p_rows[0]["tags"] = "core; identity"
        with open(p_csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=p_fields, lineterminator="\n")
            w.writeheader()
            w.writerows(p_rows)

        r = self._run("sync", "--apply", "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        payload = json.loads(r.stdout)
        self.assertTrue(payload["applied"])

        with open(os.path.join(self.ws, "capacity.yaml"), encoding="utf-8") as fh:
            cap = yaml.safe_load(fh)
        self.assertEqual(cap["team"][0]["leave_days"], 8)
        self.assertEqual(cap["ad_hoc_reserve_pct"], 20)

        with open(os.path.join(self.ws, "planning", "products.yaml"), encoding="utf-8") as fh:
            prod = yaml.safe_load(fh)
        self.assertIs(prod["products"][0]["active"], False)
        self.assertEqual(prod["products"][0]["tags"], ["core", "identity"])
        self.assertEqual(prod["products"][0]["extra_meta"], "keep-me")

    def test_check_py_passes(self):
        r = subprocess.run([sys.executable, CHECK], cwd=self.ws, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("register-sync: ok", r.stdout)

    def test_deliverables_backlog_yaml_roundtrip_moves_epic_and_quarter(self):
        self._write(
            "change/deliverables.yaml",
            """schema_version: 1
context: platform-team
deliverables:
  - id: D058
    name: Service token policy
    epic_id: WI-001
    planning_period: Q2-FY27
    owner: alex
    points: 5
    state: drafted
    approval: approved
""",
        )
        r_exp = self._run("export", "--register", "deliverables")
        self.assertEqual(r_exp.returncode, 0, r_exp.stdout + r_exp.stderr)
        d_csv = os.path.join(self.ws, "change", "registers", "deliverables.csv")
        with open(d_csv, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
            fieldnames = list(rows[0].keys())
        rows[0]["epic_id"] = "WI-009"
        rows[0]["planning_period"] = "Q3-FY27"
        with open(d_csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        r_sync = self._run("sync", "--apply", "--register", "deliverables")
        self.assertEqual(r_sync.returncode, 0, r_sync.stdout + r_sync.stderr)
        with open(os.path.join(self.ws, "change", "deliverables.yaml"), encoding="utf-8") as fh:
            doc = yaml.safe_load(fh)
        self.assertEqual(doc["context"], "platform-team")
        self.assertEqual(doc["deliverables"][0]["id"], "D058")
        self.assertEqual(doc["deliverables"][0]["epic_id"], "WI-009")
        self.assertEqual(doc["deliverables"][0]["planning_period"], "Q3-FY27")


if __name__ == "__main__":
    unittest.main()
