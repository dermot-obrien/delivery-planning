# SPDX-License-Identifier: Apache-2.0
"""A sprint's named share of the quarter budget.

    python -m unittest discover -s tests/quarter-planning
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SKILL = os.path.join(REPO, 'skills', 'quarter-planning')
QUARTER = os.path.join(SKILL, 'bin', 'quarter.py')
FIXTURE = os.path.join(HERE, 'fixture')
sys.path.insert(0, os.path.join(SKILL, 'src'))

from sprints import sprint_share_warning  # noqa: E402


class SprintShareTest(unittest.TestCase):

    def test_silent_when_no_budget_is_recorded(self):
        rows = [{'period_id': 'S1', 'type': 'sprint', 'budget_share': '40'}]
        self.assertIsNone(sprint_share_warning(rows, None))

    def test_silent_when_no_sprint_names_a_share(self):
        rows = [
            {'period_id': 'M1', 'type': 'month', 'budget_share': '100'},
            {'period_id': 'S1', 'type': 'sprint'},
            {'period_id': 'S2', 'type': 'Sprint', 'budget_share': ''},
            {'period_id': 'S3', 'type': 'sprint', 'budget_share': 'n/a'},
        ]
        self.assertIsNone(sprint_share_warning(rows, 10))

    def test_silent_when_the_named_shares_fit(self):
        rows = [
            {'period_id': 'S1', 'type': 'sprint', 'budget_share': '6'},
            {'period_id': 'S2', 'type': 'sprint', 'budget_share': 4},
        ]
        self.assertIsNone(sprint_share_warning(rows, 10))

    def test_warns_when_the_named_shares_pass_the_budget(self):
        rows = [
            {'period_id': 'S1', 'type': 'sprint', 'budget_share': '6'},
            {'period_id': 'S2', 'type': 'sprint', 'budget_share': '5'},
        ]
        self.assertEqual(
            sprint_share_warning(rows, 10),
            'the named sprint shares total 11.0, past the quarter budget of 10.0 (S1 6.0, S2 5.0)',
        )


class SprintShareReport(unittest.TestCase):
    """The fixture names no sprint share, so the check stays out of its report."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='qp-sprint-')
        self.ws = os.path.join(self.tmp, 'ws')
        shutil.copytree(FIXTURE, self.ws)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_quarter(self):
        env = dict(os.environ, PYTHONIOENCODING='utf-8')
        r = subprocess.run([sys.executable, QUARTER, '--quarter', '2027-q1', '--workspace', self.ws],
                           cwd=self.ws, capture_output=True, text=True, env=env)
        return r.returncode, r.stdout + r.stderr

    def test_the_fixture_report_does_not_mention_a_sprint_share(self):
        code, out = self.run_quarter()
        self.assertEqual(code, 0, out)
        self.assertNotIn('sprint', out)

    def test_a_sprint_share_past_the_recorded_budget_warns_and_still_passes(self):
        path = os.path.join(self.ws, 'planning', '2027-q1', '2027-q1-calendar.csv')
        with open(path, encoding='utf-8') as fh:
            text = fh.read()
        text = text.replace('period_id,type,start,end,working_days,note',
                            'period_id,type,start,end,working_days,note,budget_share', 1)
        text = text.replace('2027-01,month,', '2027-01,sprint,', 1)
        # The first data row is the one just retitled. Give it a share past the 38.5 budget.
        lines = text.splitlines()
        lines[1] = lines[1].rstrip() + ',40'
        for i in range(2, len(lines)):
            if lines[i].strip():
                lines[i] = lines[i].rstrip() + ','
        with open(path, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('\n'.join(lines) + '\n')
        code, out = self.run_quarter()
        self.assertEqual(code, 0, out)
        self.assertIn(
            'WARNING the named sprint shares total 40.0, past the quarter budget of 38.5 (2027-01 40.0)',
            out,
        )
