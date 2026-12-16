# SPDX-FileCopyrightText: 2026 Dermot O'Brien
# SPDX-License-Identifier: Apache-2.0
"""Tests for the fluid AAW-native deliverables-vs-capacity sanity check."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SKILL = os.path.join(REPO, "skills", "quarter-planning")
QUARTER = os.path.join(SKILL, "bin", "quarter.py")
CHECK = os.path.join(SKILL, "bin", "check.py")


class AawSanityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="qp-aaw-")
        self.ws = os.path.join(self.tmp, "ws")
        os.makedirs(os.path.join(self.ws, "change", "work-items", "WI-001-identity"))
        os.makedirs(os.path.join(self.ws, "change", "work-items", "WI-002-bau"))
        os.makedirs(os.path.join(self.ws, "change", "work-items", "WI-003-adhoc"))
        os.makedirs(os.path.join(self.ws, "change", "planning", "q2-fy27"))

        self._write("change/work-items/WI-001-identity/progress.yaml", """
schema_version: 4
work_item_id: WI-001
title: Identity platform
status: planning
work_item_level: epic
ongoing: false
planning_period: Q2-FY27
approval: approved
deliverables:
  - id: WI-001-D1
    name: Federation spec
    points: 10
    owner: alex
    state: planned
    approval: approved
  - id: WI-001-D2
    name: Stretch token rotation
    points: 20
    owner: alex
    state: planned
    approval: draft
  - id: WI-001-D3
    name: Unsized audit guide
    state: planned
    approval: draft
activities: []
""")
        self._write("change/work-items/WI-002-bau/progress.yaml", """
schema_version: 4
work_item_id: WI-002
title: Platform upkeep
status: idle
work_item_level: epic
ongoing: true
deliverables:
  - id: WI-002-D1
    name: Quarterly dependency refresh
    points: 5
    state: planned
    approval: draft
activities: []
""")
        self._write("change/work-items/WI-003-adhoc/progress.yaml", """
schema_version: 4
work_item_id: WI-003
title: Shared logging fix
status: in_progress
work_item_level: epic
related_work_item_ids: [WI-001]
deliverables:
  - id: WI-003-D1
    name: Patched logger
    points: 3
    state: drafted
    approval: approved
activities: []
""")
        self._write("change/planning/q2-fy27/capacity.yaml", """
schema_version: 2
quarter: Q2-FY27
working_days: 60
usable_fraction: 0.7
person_days_per_point: 1.0
ad_hoc_reserve_pct: 20
team:
  - id: alex
    name: Alex
    allocation_pct: 100
    leave_days: 10
""")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, rel, text):
        p = os.path.join(self.ws, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text.lstrip())

    def _run(self, *args):
        return subprocess.run(
            [sys.executable, QUARTER, "--workspace", self.ws, *args],
            cwd=self.ws, capture_output=True, text=True,
        )

    def test_auto_detects_aaw_workspace_and_is_advisory_by_default(self):
        # Alex: (60 - 10) * 1.0 * 0.7 / 1.0 = 35.0 gross; less 20% reserve = 28.0 net.
        # WI-001: 10 committed + 20 proposed = 30 total (over 28 net), plus 1 unsized.
        r = self._run("--quarter", "Q2-FY27", "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = json.loads(r.stdout)
        self.assertAlmostEqual(data["capacity"]["gross_points"], 35.0)
        self.assertAlmostEqual(data["capacity"]["net_points"], 28.0)
        self.assertAlmostEqual(data["totals"]["committed_points"], 10.0)
        self.assertAlmostEqual(data["totals"]["proposed_points"], 20.0)
        self.assertAlmostEqual(data["totals"]["ongoing_points"], 5.0)
        self.assertAlmostEqual(data["totals"]["ad_hoc_points"], 3.0)
        self.assertEqual(len(data["unsized"]), 1)
        self.assertEqual(data["unsized"][0]["id"], "WI-001-D3")

    def test_strict_fails_when_committed_exceeds_net_capacity(self):
        # Make the 20pt deliverable approved too -> 30 committed > 28 net.
        p = os.path.join(self.ws, "change/work-items/WI-001-identity/progress.yaml")
        with open(p, encoding="utf-8") as fh:
            txt = fh.read().replace(
                "Stretch token rotation\n    points: 20\n    owner: alex\n    state: planned\n    approval: draft",
                "Stretch token rotation\n    points: 20\n    owner: alex\n    state: planned\n    approval: approved",
            )
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(txt)
        r_adv = self._run("--sanity", "--quarter", "Q2-FY27")
        self.assertEqual(r_adv.returncode, 0, "advisory mode still exits 0 over capacity")
        self.assertIn("OVER", r_adv.stdout)
        r_strict = self._run("--sanity", "--quarter", "Q2-FY27", "--strict")
        self.assertEqual(r_strict.returncode, 1)
        self.assertIn("STRICT FAIL", r_strict.stdout)

    def test_check_py_passes_in_aaw_workspace_without_toml(self):
        env = dict(os.environ, SKILL_DIR=SKILL)
        r = subprocess.run([sys.executable, CHECK], cwd=self.ws, env=env,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("quarter-planning: ok (AAW mode)", r.stdout)

    def test_optional_register_sizes_typed_deliverables(self):
        self._write(".aaw-config.yaml", "deliverables_register: ./types.csv\n")
        self._write("types.csv", "id,name,base_story_points\nDLV-AUD,Audit guide,4\n")
        p = os.path.join(self.ws, "change/work-items/WI-001-identity/progress.yaml")
        with open(p, encoding="utf-8") as fh:
            txt = fh.read().replace(
                "name: Unsized audit guide",
                "type: DLV-AUD\n    name: Unsized audit guide",
            )
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(txt)
        r = self._run("--sanity", "--quarter", "Q2-FY27", "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(len(data["unsized"]), 0)
        self.assertAlmostEqual(data["totals"]["proposed_points"], 24.0)

    def test_deliverables_backlog_yaml_merges_into_sanity_check(self):
        self._write(
            "change/deliverables.yaml",
            """schema_version: 1
context: platform-team
deliverables:
  - id: D058
    name: Token rotation policy
    epic_id: WI-001
    planning_period: Q2-FY27
    owner: alex
    points: 6
    state: drafted
    approval: approved
  - id: D059
    name: Unassigned Q2 item
    epic_id: null
    planning_period: Q2-FY27
    owner: sam
    points: 4
    state: planned
    approval: draft
  - id: D060
    name: Future Q3 item
    epic_id: null
    planning_period: Q3-FY27
    points: 9
    state: planned
    approval: draft
""",
        )
        r = self._run("--sanity", "--quarter", "Q2-FY27", "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["context"], "platform-team")
        self.assertAlmostEqual(data["totals"]["committed_points"], 16.0)
        self.assertAlmostEqual(data["totals"]["proposed_points"], 24.0)


if __name__ == "__main__":
    unittest.main()
