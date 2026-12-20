# Data contract

What this skill reads, so any workspace can supply it, whether or not it uses a work-management framework. The same shapes are published as the bundle's ontology module, `ontology/delivery.schema.json`, which builds on the work layer of AI-Assisted Work. Every location comes from `[suite.quarter-planning]` in the workspace's `.agents/skill-bindings.toml`; nothing has a default path. `tests/quarter-planning/fixture/` is a complete, minimal workspace that satisfies this contract, and is the quickest way to see every file in context.

`{quarter}` in a path binding is the quarter's slug, such as `2027-q1`. `slugPattern` says how a slug is spelt, as a regular expression with named groups, and `quarterLabel` builds the label the model records from those groups. The defaults read `fy30-q1` as `Q1-FY30`; `tests/quarter-planning/fixture/` declares `^(?P<y>\d{4})-q(?P<q>[1-4])$` and `{y}-Q{q}`, which read `2027-q1` as `2027-Q1`.

## Required

| Binding | What it is | Shape |
|---|---|---|
| `sources` | A folder holding the planning model | The three YAML files below |
| `calendar` | The quarter's calendar | CSV: `period_id, type, start, end, working_days, note`, and optional `budget_share` on a `type` of `sprint` |
| `basis` | The quarter's planning assumptions | CSV: `parameter, value, unit, basis`, with at least `working_days`, `usable_fraction` and `person_days_per_point` |
| `resourcing` | One row per person per piece of work | CSV: `stakeholder_id, name, role, allocation_pct, gross_capacity_points, leave_working_days, adjustment_points, capacity_points, work_item_id, share_of_allocation_pct, counts_against_enabler_capacity, adjustment_reason` |
| `register` | The deliverable types an epic can produce | CSV: `id, name, stages, base_story_points, used, description` |
| `quarterDir` | The quarter's folder, holding its plan documents | A folder |

The delivery ontology also defines the team (`Team`: an id, a name, an optional Team Topologies `type` and its `member_ids`), and an `Allocation` may name the team a person's share is given in. The resourcing CSV above has no team column: quarter-planning reads capacity per person, and names teams only through the product register's `team`. A framework above this one links teams to what they own and operate.

### The planning model, in `sources`

`work_item.yaml` holds the epics, under a top-level `work_item:` list. An epic has:

| Field | Required | Meaning |
|---|---|---|
| `id` | Yes | The epic's identifier, such as `EP-001` |
| `title` | Yes | One line |
| `quarter` | Yes | The quarter label it is planned in, such as `2027-Q1` |
| `budget_points` | Stage 1 | The points allocated to it from the resourcing |
| `planned_points` | Stage 2 | The sum of its deliverables' sizes |
| `deliverables` | Stage 2 | A list, each with `id`, `deliverable_id` (a type in the register), `name`, `owner_stakeholder_id`, `state` and `approval` |
| `approval` | No | Its approval stage, always read. The stages are `approvalStages`, which defaults to `draft, sized, validated, approved`; absent means the first stage |
| `lane`, `flows` | No | Its lane, a capability or capability area, and each flow's `stage_from` and `stage_to`, when a `ladder` is bound |
| `home` | No | Its folder under `epicsDir`, for the epic card |
| `site_route` | No | The route of its published page, for `--links` |
| `external_refs` | No | `system` and `external_id` pairs, such as a tracker key, for `--links` with `externalRefSystem` |

`work_plan.yaml` holds the quarterly plan under `work_plan:`: a record with `id`, `plan_type: quarterly`, `quarter`, `planned_start`, `planned_end`, `status` and `work_item_ids`, the epics and other work the quarter commits to.

`work_item.yaml` and `work_plan.yaml` must both exist. `activity.yaml` is optional, and holds the stories under `activity:`: each with `id`, `work_item_id` (its epic), `title`, and optionally `site_route` and `request_ids`.

The skill edits `work_item.yaml` only through `--apply`, in place, keeping comments.

## Optional

| Binding | Turns on | Shape |
|---|---|---|
| `ladder` | Framing epics against a stage ladder | CSV: `stage, name, description`, in ascending order. The optional columns `builds`, `band`, `moved_by` and `consumable` are read by the stage-grid skill and ignored here |
| `epicsDir`, `cardsDir` | Generated epic cards | Folders |
| `requests`, `products` | The feature-request layer | CSVs, described in [feature-requests.md](feature-requests.md) |
| `siteUrl`, `externalRefSystem` | Links from plan documents to epic and story pages | A URL, and a `system` name |
| `approvalStages`, `tolerance`, `playbook`, `commands` | Approval tracking, the tolerance within which two figures in the integrity comparisons count as agreeing, a link to the workspace's own method, and the commands its reports suggest | See `inputs.toml` |
| `workItemsDir` | Reading epics and stories from work-item folders as well | See below |

## Work-item folders (optional)

A workspace that manages work as one folder per work item, as AI-Assisted Work does, can bind `workItemsDir`. Each `<workItemsDir>/*/progress.yaml` with `work_item_level: epic` and a `planning_period` equal to the quarter's label is then read as an epic, mapped onto the `work_item.yaml` fields, and its activities as stories. Where both stores hold the same epic, `work_item.yaml` wins and the clash is reported.

Nothing else needs a framework. A workspace that keeps its epics in `work_item.yaml` alone, written by hand or generated from a tracker, satisfies the contract in full.

## Checking a workspace

Before any quarter exists, `bin/check.py`, run from the workspace root, checks the binding: the six required paths declared, every declared path resolving (up to `{quarter}`), `slugPattern` compiling and supplying `quarterLabel`'s fields, and PyYAML installed.

```bash
python <skills>/quarter-planning/bin/check.py
```

For a quarter:

```bash
python <skills>/quarter-planning/bin/quarter.py --quarter <slug>
```

It reads everything above, and names any binding that is missing, any file that is absent and any record that breaks the chain from the calendar through to the products.

## Stages, once called rungs

Before quarter-planning 3.7.0 a stage was called a rung. The old names are still read, so a workspace need not change: the ladder's `rung` column, a flow's `rung_from`, `rung_to` and `rung_reached`, and the register's `rung` column, read as a type's only stage. Write the new names: `stage`, `stage_from`, `stage_to`, `stage_reached`, the register's `stages` (a type can be produced at several, separated by `;`), and `stage` on a product for the one stage it is for.
