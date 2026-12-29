#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test ontology/delivery.schema.json against the quarter-planning fixture, and against
cases it must refuse.

Every file of tests/quarter-planning/fixture/ that the data contract describes is
read as the skill reads it, written out as JSON, and validated with
scripts/validate-bundle.mjs, which resolves the work and
architecture ontologies from scripts/vendor/.

Needs Python 3.9 or newer with PyYAML, and Node.js 18 or newer.

    python scripts/test_ontology.py
"""
from __future__ import annotations

import copy
import csv
import datetime
import json
import os
import subprocess
import sys
import tempfile

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURE = os.path.join(ROOT, "tests", "quarter-planning", "fixture")
VALIDATOR = os.path.join(ROOT, "scripts", "validate-bundle.mjs")
MODULE = "pkg:generic/dermot-obrien/delivery-planning/delivery-ontology"


def load_yaml(*parts):
    with open(os.path.join(FIXTURE, *parts), encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_csv(*parts):
    with open(os.path.join(FIXTURE, *parts), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def as_json(value):
    """YAML reads an unquoted date as a date; the model means the text."""
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    raise TypeError(type(value))


failures = 0


def check(label, value, definition, ok, tmp):
    global failures
    path = os.path.join(tmp, "instance.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(value, fh, default=as_json)
    r = subprocess.run(["node", VALIDATOR, "--schemas", os.path.join(ROOT, "ontology"),
                        "--instance", path, "--schema", f"{MODULE}#/$defs/{definition}"],
                       capture_output=True, text=True)
    passed = (r.returncode == 0) == ok
    print(f"{'  ok  ' if passed else ' FAIL '} {label}")
    if not passed:
        failures += 1
        print("        " + ("\n        ".join(r.stdout.splitlines()) if ok else "was accepted, and should have been refused"))


def main():
    work_item = load_yaml("planning", "model", "work_item.yaml")
    activity = load_yaml("planning", "model", "activity.yaml")
    work_plan = load_yaml("planning", "model", "work_plan.yaml")
    progress = load_yaml("work-items", "WI-002", "progress.yaml")
    rows = {
        "DeliverableType": load_csv("registers", "deliverable-types.csv"),
        "LadderStage": load_csv("registers", "ladder.csv"),
        "CalendarPeriod": load_csv("planning", "2027-q1", "2027-q1-calendar.csv"),
        "PlanningAssumption": load_csv("planning", "2027-q1", "2027-q1-planning-basis.csv"),
        "Allocation": load_csv("planning", "2027-q1", "2027-q1-resourcing.csv"),
    }
    with tempfile.TemporaryDirectory() as tmp:
        check("work_item.yaml matches WorkItemFile", work_item, "WorkItemFile", True, tmp)
        check("activity.yaml matches ActivityFile", activity, "ActivityFile", True, tmp)
        check("work_plan.yaml matches WorkPlanFile", work_plan, "WorkPlanFile", True, tmp)
        check("work-items/WI-002/progress.yaml matches Epic", progress, "Epic", True, tmp)
        for definition, table in rows.items():
            for i, row in enumerate(table):
                check(f"row {i + 1} matches {definition}", row, definition, True, tmp)
        check("a product matches Product",
              {"id": "PD-001", "name": "Example product", "platform": "PL-001", "team": "Team A"},
              "Product", True, tmp)
        check("a product whose platform is not an id still matches Product",
              {"id": "PD-002", "name": "Named product", "platform": "Data platform"},
              "Product", True, tmp)
        request = {"id": "FRQ-001", "title": "Example request", "product": "PD-001", "epic": "EP-001",
                   "status": "backlog", "requested_by": "ana", "value": "8",
                   "time_criticality": "5", "risk_reduction": "3", "job_size": "5"}
        check("a feature request matches FeatureRequest", request, "FeatureRequest", True, tmp)

        x = copy.deepcopy(request)
        x["job_size"] = "4"
        check("a WSJF factor off the scale is refused", x, "FeatureRequest", False, tmp)
        x = copy.deepcopy(request)
        del x["product"]
        check("a feature request with no product is refused", x, "FeatureRequest", False, tmp)
        x = copy.deepcopy(work_item)
        del x["work_item"][0]["quarter"]
        check("an epic record with no quarter is refused", x, "WorkItemFile", False, tmp)
        x = copy.deepcopy(progress)
        x["work_item_level"] = "workstream"
        check("a workstream is not an Epic", x, "Epic", False, tmp)
        x = copy.deepcopy(progress)
        x["deliverables"][0]["state"] = "done"
        check("the work layer still applies: a deliverable state it does not know is refused",
              x, "Epic", False, tmp)
        x = copy.deepcopy(progress)
        x["activities"] = [{"id": "WI-002-A1", "title": "Story", "status": "pending",
                            "request_ids": "FRQ-001"}]
        check("request_ids must be a list", x, "Epic", False, tmp)

        # The stage grid: the ladder's optional columns, the increment and its steps.
        check("a stage with what is built and who moves it matches LadderStage",
              {"stage": "R2", "name": "Bounded", "builds": "Building block set; Scenario list",
               "moved_by": "architecture", "consumable": "no"}, "LadderStage", True, tmp)
        x = copy.deepcopy(progress)
        x["deliverables"][0]["stage"] = "R1"
        x["deliverables"][0]["stage_reason"] = "A capability catalogue names, it does not bound"
        check("a deliverable for its own stage matches Epic", x, "Epic", True, tmp)
        increment = {"id": "CI-2027-Q1-LN1", "lane": "LN-1", "period": "2027-Q1",
                     "flows": [{"flow": "Order intake", "stage_from": "R1", "stage_to": "R3"}],
                     "epic_ids": ["WI-002"], "criterion_ids": [],
                     "outcomes": [{"text": "Orders taken on the new channel", "status": "delivered this period", "stage": "R4"}]}
        check("an increment matches CapabilityIncrement", increment, "CapabilityIncrement", True, tmp)
        x = copy.deepcopy(increment)
        del x["lane"]
        check("an increment with no lane is refused", x, "CapabilityIncrement", False, tmp)
        x = copy.deepcopy(increment)
        x["outcomes"] = [{"status": "delivered"}]
        check("an outcome with no text is refused", x, "CapabilityIncrement", False, tmp)
        x = copy.deepcopy(increment)
        x["element_ids"] = ["BB-14", "CTX-1"]
        check("an increment may name further elements", x, "CapabilityIncrement", True, tmp)
        x = copy.deepcopy(increment)
        x["platform"] = "PL-001"
        x["depends_on"] = ["PL-002", "CI-2027-Q1-LN2"]
        check("an increment may name a platform and what it depends on", x, "CapabilityIncrement", True, tmp)
        x = copy.deepcopy(increment)
        x["element_ids"] = "BB-14"
        check("element_ids must be a list", x, "CapabilityIncrement", False, tmp)
        x = copy.deepcopy(increment)
        x["initiative_ids"] = ["IN-001"]
        check("an increment may name the initiatives that carry it", x, "CapabilityIncrement", True, tmp)
        x["initiative_ids"] = "IN-001"
        check("initiative_ids must be a list", x, "CapabilityIncrement", False, tmp)
        # What an architecture says changes, and the period it closes in.
        planned = dict(increment, closes_change_ids=["AST-002-C1", "AST-002-C2"], towards_state="AST-002")
        check("an increment may close changes between architecture states", planned, "CapabilityIncrement", True, tmp)
        check("a change that is not AST-NNN-C<n> is refused", dict(planned, closes_change_ids=["Migrate the data"]), "CapabilityIncrement", False, tmp)
        check("a state that is not AST-NNN is refused", dict(planned, towards_state="2027-Q1"), "CapabilityIncrement", False, tmp)
        check("a product may name its product page", {"id": "PD-001", "name": "Example", "product_id": "PRD-001"}, "Product", True, tmp)
        check("a product page that is not PRD-NNN is refused", {"id": "PD-001", "name": "Example", "product_id": "Example"}, "Product", False, tmp)

        # The architecture profiles.
        typed = {"id": "CI-1", "lane": "CAP-021", "period": "2027-Q1", "platform": "PL-003", "element_ids": ["ABB-012", "identity-broker"]}
        check("an increment on architecture elements is an ArchitectureIncrement", typed, "ArchitectureIncrement", True, tmp)
        check("its platform must be PL-NNN", dict(typed, platform="Identity"), "ArchitectureIncrement", False, tmp)
        check("it still needs a period", {k: v for k, v in typed.items() if k != "period"}, "ArchitectureIncrement", False, tmp)
        work = {"schema_version": 3, "version": 1, "work_item_id": "WI-010", "title": "Decide the identity broker",
                "type": "architecture", "status": "in_progress", "work_item_level": "epic",
                "advances_criterion_ids": ["OC-001-M1"], "platform": "PL-003", "context_ids": ["orders", "BC-001"],
                "deliverables": [{"id": "WI-010-D1", "name": "Broker decision", "state": "accepted",
                                  "artefact_kind": "decision-record", "artefact_ids": ["DR-004"]}],
                "activities": [{"id": "WI-010-A1", "title": "Record the decision", "produces": "WI-010-D1",
                                "status": "completed", "capability": "CAP-021", "deployable_unit_ids": ["SV-002"]}]}
        check("a work item that changes architecture is ArchitectureWork", work, "ArchitectureWork", True, tmp)
        for label, path, value in (
                ("an artefact kind the architecture does not name is refused", ("deliverables", 0, "artefact_kind"), "memo"),
                ("a criterion that is not an outcome measure is refused", ("advances_criterion_ids",), ["OC-001"]),
                ("a platform that is not PL-NNN is refused", ("platform",), "Identity"),
                ("an activity's capability that is not CAP-NNN is refused", ("activities", 0, "capability"), "identity"),
                ("a deliverable state the work layer does not know is refused", ("deliverables", 0, "state"), "done")):
            x = copy.deepcopy(work)
            node = x
            for step in path[:-1]:
                node = node[step]
            node[path[-1]] = value
            check(label, x, "ArchitectureWork", False, tmp)
        check("the work layer's WorkItem is passed on", {"schema_version": 4, "work_item_id": "WI-002", "title": "Orders", "status": "planning", "work_item_level": "workstream"}, "WorkItem", True, tmp)
        team = {"id": "TM-1", "name": "Orders", "type": "stream-aligned", "member_ids": ["SH-1"]}
        check("a team matches Team", team, "Team", True, tmp)
        check("a team with no name is refused", {"id": "TM-1"}, "Team", False, tmp)
        check("a team type outside Team Topologies is refused", dict(team, type="squad"), "Team", False, tmp)
        check("an allocation may name its team",
              {"stakeholder_id": "SH-1", "work_item_id": "WI-002", "share_of_allocation_pct": 50, "team": "TM-1"}, "Allocation", True, tmp)
        check("a plateau matches Plateau",
              {"period": "2027-Q1", "capabilities": [
                  {"capability": "LN-1", "increment": "CI-2027-Q1-LN1", "stage": "R4",
                   "flows": [{"flow": "Order intake", "stage": "R4"}],
                   "in_service": ["LN-1", "BB-14"]}]},
              "Plateau", True, tmp)
        check("a plateau with no period is refused", {"capabilities": []}, "Plateau", False, tmp)
        check("a platform roadmap matches PlatformRoadmap",
              {"period": "2027-Q1", "platforms": [{"platform": "PL-001", "increments": ["CI-2027-Q1-LN1"]}]},
              "PlatformRoadmap", True, tmp)
        check("epic lanes match EpicLanes",
              {"epic": "WI-002", "lanes": ["LN-1"]}, "EpicLanes", True, tmp)
        x = copy.deepcopy(progress)
        x["use_case_ids"] = ["UC-1"]
        x["platform"] = "PL-003"
        check("an epic may cite use cases and a platform", x, "Epic", True, tmp)
        check("a sprint may name a share of the budget",
              {"period_id": "S1", "type": "sprint", "start": "2027-01-04", "end": "2027-01-15",
               "working_days": "10", "budget_share": "12.5"},
              "CalendarPeriod", True, tmp)
        check("a sprint may name no share",
              {"period_id": "S2", "type": "sprint", "start": "2027-01-18", "end": "2027-01-29",
               "working_days": 10},
              "CalendarPeriod", True, tmp)
        check("the old rung names still validate", {"rung": "R2", "name": "Bounded"}, "LadderRung", True, tmp)
        check("a type can be produced at several stages",
              {"id": "plan", "name": "Plan", "stages": "R1;R2", "base_story_points": 1}, "DeliverableType", True, tmp)
        check("a flow with neither stage names is refused", {"flow": "Intake"}, "Flow", False, tmp)
        check("a step matches IncrementStep",
              {"increment": "CI-2027-Q1-LN1", "stage": "R2", "deliverable_ids": ["WI-002-D1"]}, "IncrementStep", True, tmp)
        check("a lightweight capacity.yaml matches QuarterCapacity",
              {"schema_version": 2, "quarter": "Q2-FY27", "working_days": 60, "usable_fraction": 0.7,
               "person_days_per_point": 1.0, "ad_hoc_reserve_pct": 15,
               "team": [{"id": "alex", "name": "Alex", "allocation_pct": 100, "leave_days": 5}]},
              "QuarterCapacity", True, tmp)
        check("a context-scoped deliverables.yaml matches DeliverablesBacklog",
              {"schema_version": 1, "context": "platform-team",
               "deliverables": [
                   {"id": "D058", "name": "Service token policy", "epic_id": "WI-002",
                    "planning_period": "Q2-FY27", "points": 5, "state": "drafted", "approval": "approved"},
                   {"id": "D059", "name": "Unscheduled backlog item", "epic_id": None,
                    "planning_period": None, "points": 8, "state": "planned", "approval": "draft"}
               ]},
              "DeliverablesBacklog", True, tmp)

    print(f"\n{failures} failure(s)." if failures else "\ndelivery.schema.json: all cases pass.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
