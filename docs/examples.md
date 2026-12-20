<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Examples

Where to find a working example of each part of `quarter-planning`.

| Example | Where | Shows |
|---|---|---|
| The quick start workspace | [quick-start.md](quick-start.md) | The smallest workspace that validates: six inputs, two people, two epics, three products. Built from nothing in about ten minutes |
| The test workspace | [`tests/quarter-planning/fixture/`](../tests/quarter-planning/fixture) | A complete, minimal workspace that binds the optional keys for the stage ladder, epic folders and cards, work-item folders and links: `slugPattern`, `quarterLabel`, `ladder`, `epicsDir`, `cardsDir`, `workItemsDir`, `siteUrl` and `externalRefSystem`. It leaves the feature-request layer (`requests`, `products`, `requestStatuses`), `playbook` and `commands` unbound, and `tolerance` and `approvalStages` at their defaults. It passes the validation as it stands, and every test starts from a copy of it |
| Its bindings | [`tests/quarter-planning/fixture/.agents/skill-bindings.toml`](../tests/quarter-planning/fixture/.agents/skill-bindings.toml) | A `slugPattern` of the form `2027-q1`, `{quarter}` in file names as well as folders, and the optional keys for the ladder, cards, work-item folders and links |
| A calendar with holidays | [`tests/quarter-planning/fixture/planning/2027-q1/2027-q1-calendar.csv`](../tests/quarter-planning/fixture/planning/2027-q1/2027-q1-calendar.csv) | Three monthly periods whose working days are fewer than their weekdays, so the report derives the public holidays |
| Resourcing with leave and run work | [`tests/quarter-planning/fixture/planning/2027-q1/2027-q1-resourcing.csv`](../tests/quarter-planning/fixture/planning/2027-q1/2027-q1-resourcing.csv) | Booked leave with its reason, and a share that does not count against enabler capacity (`RUN`) |
| Epics with framing, overrides and routes | [`tests/quarter-planning/fixture/planning/model/work_item.yaml`](../tests/quarter-planning/fixture/planning/model/work_item.yaml) | `lane`, `flows`, `home`, `site_route`, `external_refs`, and a product overriding its type's points with a reason |
| An epic from a work-item folder | [`tests/quarter-planning/fixture/work-items/WI-002/progress.yaml`](../tests/quarter-planning/fixture/work-items/WI-002/progress.yaml) | The `progress.yaml` fields read when `workItemsDir` is bound |
| A stage ladder | [`tests/quarter-planning/fixture/registers/ladder.csv`](../tests/quarter-planning/fixture/registers/ladder.csv) | Five stages, least defined first, and the register's `stages` column naming what each type evidences |
| A plan document with links | [`tests/quarter-planning/fixture/planning/2027-q1/2027-q1-plan.md`](../tests/quarter-planning/fixture/planning/2027-q1/2027-q1-plan.md) | Reference links labelled by epic id, story id and tracker key, before `--links` points them at pages |
| An epic folder | [`tests/quarter-planning/fixture/epics/EP-001-example/index.md`](../tests/quarter-planning/fixture/epics/EP-001-example/index.md) | The hand-written home a card links to. [epic-cards.md](references/epic-cards.md) has the recommended outline |
| Feature requests | [`tests/quarter-planning/test_quarter.py`](../tests/quarter-planning/test_quarter.py), the feature-request tests | Request and product registers written by the tests, since the fixture leaves the layer unbound. [feature-requests.md](references/feature-requests.md) has the columns |
| A knowledge graph and a class view | [`skills/knowledge-graph/examples/workspace/`](../skills/knowledge-graph/examples/workspace) | A graph map over JSON and CSV records, typed by two ontology modules, with a `delivery` view of epics and stories. From that folder: `node ../../scripts/graph.mjs build --view delivery` |

## Running the test workspace

Copy it somewhere and run the skill against it, so nothing in the repository changes.

bash:

```bash
cp -r tests/quarter-planning/fixture ../qp-example
cd ../qp-example
python ../delivery-planning/skills/quarter-planning/bin/quarter.py --quarter 2027-q1
```

PowerShell:

```powershell
Copy-Item -Recurse tests\quarter-planning\fixture ..\qp-example
Set-Location ..\qp-example
python ..\delivery-planning\skills\quarter-planning\bin\quarter.py --quarter 2027-q1
```

These assume the repository is cloned as `delivery-planning` and you start in it. The validation passes, reads WI-002 from its work-item folder, and prints the framing against the ladder. Then try `--cards` and `--links`, which write into the copy.
