<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Changelog

Releases of the skills in this bundle, each versioned on its own and headed with the skill it belongs to. The history of `quarter-planning` before 3.4.0 is in the [AI-Assisted Work changelog](https://github.com/dermot-obrien/ai-assisted-work/blob/main/CHANGELOG.md).

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## delivery-ontology [2.1.0] - 2026-12-29

### Changed

- The ontology extends work ontology `^2.0.0`, from AI-Assisted Work's `work` 3.13.0, in place of `^1.0.0`. It uses none of the types that version removed, and no record has to change. A workspace that resolves this module's references needs work ontology 2.0.0 beside it.

### Added

- An epic and a story take `element_refs` from the work ontology: a list of what the work changes, each by its own identifier. Optional.

## delivery-ontology [2.0.0] - 2026-12-29

### Changed

- The ontology now also extends the architecture ontology of Architecture Continuum, `^4.0.0`, which until its 4.0.0 extended this one. A workspace that resolves this module's references needs that module beside it, as `scripts/vendor/architecture.schema.json` is here. Every record that validated against 1.7.2 still validates.
- `Team` is the architecture ontology's type.

### Added

- `ArchitectureWork`, `ArchitectureActivity`, `ArchitectureDeliverable` and `ArchitectureIncrement`, moved here from the architecture ontology with their names and fields.
- `closes_change_ids` and `towards_state` on a capability increment, the changes between architecture states it closes and the state it moves towards, and `product_id` on a product. All optional.

## stage-grid [0.1.3] - 2026-12-29

### Changed

- The SKILL.md and the configuration reference describe a ladder stage's band without naming a framework above this one. No behaviour changes.

## knowledge-graph [0.4.2] - 2026-12-29

### Changed

- The graph map reference says a lane's primary element is read from the architecture, which this bundle now builds on, rather than from a framework above it. No behaviour changes.

## knowledge-graph [0.4.1] - 2026-12-21

### Changed

- The platform reading describes `PL-NNN` as the skill's current default pattern. The delivery ontology still leaves a platform reference in the workspace's own form. Making the pattern a setting stays deferred.

## knowledge-graph [0.4.0] - 2026-12-20

### Changed

- The optional cross-platform check reads `platformOrder`, listed from the bottom up, which the installing repository supplies, and warns that a dependency is ranked higher. Each entry is one platform id or an array of platform ids that form a group of equal rank; a platform may depend on platforms in its own entry or an earlier one, and only a dependency on a later entry warns. A plain list of ids still works. `platformLayers` is deprecated, takes the same form and is still read. The references and the plateau reading name no higher framework's elements, the increment and building-block roles match the delivery ontology and name no higher framework, and the licence names only AI-Assisted Work.
- The class view examples use the delivery ontology's own classes, such as `delivery:Epic` with `delivery:Story` or `delivery:CapabilityIncrement`.
- The licence names one trademark, and its NOTICE is headed with this bundle's name.

## register-sync [0.2.0] - 2026-12-20

### Changed

- The capacity preset keys on `id` and edits `name`, `role`, `allocation_pct`, `leave_days` and `notes`, as `capacity.yaml` schema version 2 has them. A file still keyed on `member` needs its rows renamed.
- The custom register example in the mappings reference uses the delivery ontology's product columns. The licence says the skill was written for this repository, as its NOTICE does, and names no `pyproject.toml`.

## quarter-planning [3.8.4] - 2026-12-21

### Changed

- The products CSV contract describes `PL-NNN` as the current default pattern a platform value matches before it resolves. The root `plugin.json` carries this skill's version, 3.8.4.

## quarter-planning [3.8.3] - 2026-12-20

### Changed

- The ladder is the workspace's stage ladder in the docs, references and help. A lane is a capability or capability area in the framing warning and the card references, and a product is owned by its team rather than a platform team.
- The docstrings of `quarter.py`, `check.py` and `src/bindings.py`, the `inputs.toml` header and the sanity-check reference describe both modes: AAW mode, the default when there is no bindings file and the workspace holds `.aaw-config.yaml` or `change/work-items/`, and register mode. `quarter.py`'s docstring lists all ten sections and the `--sanity`, `--where`, `--budget` and `--backlog` runs. The licence names no `pyproject.toml`.
- The root `plugin.json` carries this skill's version, 3.8.3. It had stayed at 3.8.0, the release that added it.

## stage-grid [0.1.2] - 2026-12-20

### Fixed

- The SKILL.md names `LadderStage`, and the data contract calls the `increment` role a capability increment.
- The SKILL.md and the configuration reference say that a ladder stage's band is a group of ladder stages, unrelated to any structural band of a framework above.
- The NOTICE says `scripts/lib/bindings.mjs` is shared with this bundle's knowledge-graph skill, and the licence names no `pyproject.toml`.

## ontology [0.1.3] - 2026-12-20

### Fixed

- The licence's trademark notice names only AI-Assisted Work, and the SKILL.md states the prefix rule the code applies.
- The licence names this skill and no bundled d3, and its NOTICE is headed with this bundle's name.

## delivery-ontology [1.7.2] - 2026-12-20

### Changed

- A lane is described as a capability or capability area on the epic and the capability increment, and a ladder stage's `band` is said to be a group of ladder stages, unrelated to any structural band of a framework above. Descriptions only; no field, type or requirement changes.
- The vendored work ontology is 1.5.1, whose deliverable description says a planning layer adds a size and an approval stage.

## delivery-ontology [1.7.1] - 2026-12-20

### Changed

- The schema's note on programme, milestone, gate, commitment and slip types no longer names the layer that still defines them. The vendored work ontology is 1.5.0, where an outcome measure id is free-form. The canvases page moves to Architecture Continuum's Delivery Planning seam, since the canvases are that framework's.

## delivery-ontology [1.7.0] - 2026-12-20

### Added

- `WorkItem`, `Activity`, `Deliverable` and `Initiative`: the work layer's types passed on unchanged, so a layer above this one, such as the architecture continuum, reaches the work layer only through this one.

## delivery-ontology [1.6.0] - 2026-12-20

### Added

- `Team`, with an optional type from Team Topologies (stream-aligned, platform, enabling, complicated-subsystem) and its members; an allocation may name its `team`, and a product's `team` may be a team's id.
- `initiative_ids` on `CapabilityIncrement`: the initiatives that carry it, held on the increment because the work layer names nothing above it.

### Changed

- The ontology names nothing of a framework above it. A lane, a stage, a platform and an element are described in the workspace's own terms, without `PL-NNN`, the definition ladder or building blocks; the architecture continuum types them by extending these definitions. No field, type or requirement changes.
- `docs/architecture-continuum.md` points to the continuum's own seam standard, which now holds the binding.

## knowledge-graph [0.3.0] - 2026-12-17

### Added

- `graph.mjs roadmap` writes the roadmap view from the plateaus: for each period, every capability moved in it or before it, at the stage its latest increment left it, and everything in service by the period's end. `--period` gives one period, `--out` writes Markdown and `--json` prints the reading. A capability a period does not move is carried forward. Nothing is stored.

## knowledge-graph [0.2.3] - 2026-12-17

### Added

- Delivery ontology 1.5.0, additive: optional `platform` and `depends_on` on `CapabilityIncrement`, optional `platform` and `use_case_ids` on an epic, optional `budget_share` on `CalendarPeriod`, and derived `PlatformTouch`, `PlatformRoadmap` and `EpicLanes`. A product's `platform` resolves to `PL-NNN` when the value has that form.
- The build writes `meta.platforms` from platforms named on a period's increments and their work items, and `meta.epicLanes` from use cases those epics cite. Both readings are empty when the data is absent. An optional `platformLayers` list warns on a dependency to a higher layer, and is skipped when absent. See `docs/references/platform-roadmap.md`, `docs/references/epic-lanes.md` and `docs/references/canvases.md`.

## quarter-planning [3.8.2] - 2026-12-17

### Added

- A sprint planning period may carry `budget_share`. The check warns when the named shares add up past the quarter's recorded budget, and says nothing when no budget is recorded.

## knowledge-graph [0.2.2] - 2026-12-17

### Added

- Delivery ontology 1.4.0, additive: optional `element_ids` on `CapabilityIncrement`, and derived `Plateau` and `PlateauCapability`. The increment is the construct overlaid on the architecture views. A plateau is what is in service at the end of a period, read from the increments and not stored.
- The build derives `deliveredBy` and `inPlateau` from each capability increment, and writes the plateau reading as `meta.plateaus`. The page and `graph.mjs show` show it. See `docs/references/roadmap-overlay.md`.

## quarter-planning [3.8.1] - 2026-12-16

### Changed

- The data contract says an epic may span quarters: `planning_period` names the quarter its current slice is committed to, and the figures read are that slice's. No field or behaviour changes.

## knowledge-graph [0.2.1] - 2026-12-16

### Changed

- The epic role, and the example workspace's epic, describe an epic that may span periods, each committing a sized slice.

## ontology [0.1.2] - 2026-12-16

### Changed

- The example delivery module's epic may span periods, each committing a sized slice.

## register-sync [0.1.0] - 2026-12-16

Three-way YAML-master <-> CSV register synchronisation for Excel editing.

### Added
- `skills/register-sync/`: new standalone skill (`bin/sync.py`, `bin/check.py`, `src/engine.py`) keeping YAML as the canonical master while projecting Excel-friendly CSVs (`deliverables.yaml` backlog, embedded `WI-*/progress.yaml` deliverables, `capacity.yaml`, or custom YAML list registers declared in `.register-sync.yaml`).
- Three-way diffing via `.sync-state.json` (`export`, `status`, `sync` dry-run and `--apply`, `--prefer yaml|csv`, `--allow-delete`, `--bom` for Windows Excel UTF-8), validating enums, numbers, booleans and keys before patching only changed fields back into YAML and preserving untouched nested fields (`activities`, `tasks`, `blockers`, top-level config).
- `tests/register-sync/test_sync.py` and `docs/register-sync.md`.

## quarter-planning [3.8.0] - 2026-12-16

Fluid, AAW-native capacity sanity checks, context-scoped deliverables backlog, evergreen migration and minimal installed context.

### Added
- `quarter.py --sanity` (and automatic AAW-native mode when no `.agents/skill-bindings.toml` is present): reads `WI-*/progress.yaml` directly via `.aaw-config.yaml` (or defaults) plus optional context-scoped `deliverables.yaml` (`DeliverablesBacklog` in `delivery-ontology@1.3.0`), sizes deliverables from inline `points` or optional `deliverables_register`, accounts for `ongoing: true` epics and ad hoc/cross-epic items, and compares committed (`approval: approved`) and proposed deliverables against a single inputs-only `capacity.yaml` (`schema_version: 2`, `QuarterCapacity`) with zero derived totals required. Advisory by default; pass `--strict` to fail when committed deliverables exceed net capacity or are unsized.
- Evergreen on-demand migration guide (`skills/quarter-planning/references/migrate.md`) and version gate in `SKILL.md` for upgrading older `capacity.yaml` or legacy 3-CSV / `work_item.yaml` setups cleanly without breaking existing workspaces.
- Root `plugin.json` (Agent Plugins 1.0) wired under `adapters.agent-plugin` in `bundle.json` and validated by `scripts/validate-bundle.mjs`.
- `tests/quarter-planning/test_sanity.py` covering fluid AAW mode, `--strict`, optional register sizing, and `check.py` AAW-mode auto-detection.

### Changed
- `bin/check.py` accepts AAW workspaces (`.aaw-config.yaml` or `change/work-items/`) with no `.agents/skill-bindings.toml` and warns on `capacity.yaml` below `schema_version: 2`.
- Minimised installed `skills/quarter-planning/` footprint: trimmed `SKILL.md` from 20.6 KB (~5,150 tokens) to ~3.4 KB (~850 tokens), consolidated 12 references into 5 focused on-demand files (full docs archived in `docs/references/`), and moved `tests/` to `tests/quarter-planning/`.
- Synced `scripts/vendor/work.schema.json` to `work-ontology@1.1.0` and updated `scripts/validate-skills.mjs` and `scripts/validate-bundle.mjs` from AI-Assisted Work.

## knowledge-graph [0.2.0], ontology [0.1.1], stage-grid [0.1.1] - 2026-10-18

Class views: the records of chosen ontology classes and the links between them.

### Added

- knowledge-graph: `graph.mjs build --classes <class,class>`, or `--view <name>` for a view named under `views` in the graph map, draws only the records of those classes (and of classes that extend them) and the links between them, one lane per class, beside the whole graph. `graph.mjs views` lists the named views. An identifier scheme may name a `class`, so two classes can share a role. See `skills/knowledge-graph/CHANGELOG.md`.
- The README, the command reference and the examples document class views.

### Changed

- ontology: its tasks point to class views for seeing records of chosen classes.
- stage-grid: its rules say to bind the whole work graph, never a class view.

## quarter-planning [3.7.1] - 2026-10-18

### Fixed

- The test fixture workspace binds `[suite.ontology]` and `[suite.knowledge-graph]`, to the knowledge-graph example's modules and map, so the post-install check that runs every skill's check over it passes for the two skills that joined the bundle.

## ontology [0.1.0], knowledge-graph [0.1.0] - 2026-10-18

The work graph joins the bundle, so the stage grid and the graph it reads ship together.

### Added

- The `ontology` skill: reads a workspace's layered ontology, written as JSON Schema modules that extend each other by `$ref`, lists and explains its classes, gives each an IRI and checks every `$ref` resolves. See `skills/ontology/CHANGELOG.md`.
- The `knowledge-graph` skill: builds a clickable graph of a workspace's work from the records it already keeps, typed by its ontology through a graph map, and reports identifiers referred to with no record. It writes the work graph `stage-grid` reads. It finds `ontology` installed beside it. See `skills/knowledge-graph/CHANGELOG.md`.
- CI runs both skills' tests and the knowledge-graph worked example, and runs for pull requests to `develop` as well as `main`.

## quarter-planning [3.7.0], stage-grid [0.1.0] - 2026-10-03

Stages, not rungs; the stage grid as a skill; the delivery ontology at 1.1.0.

### Changed

- quarter-planning says stage wherever it said rung, in its reports, cards and documentation. The model's fields follow: the ladder register's `stage` column, a flow's `stage_from`, `stage_to` and `stage_reached`, the deliverable register's `stages` column. The old names are still read, so no workspace has to change; `src/stages.py` holds the one place that knows both.
- A deliverable type is one to many with stages: the register's `stages` column lists every stage a type can be produced at, separated by `;`. A product records the one stage it is for as `stage`; without one it counts for every stage its type allows. Section 8 judges a target stage met when any product is for it.

### Added

- The `stage-grid` skill: a period's stage grid as a single-page app. Lanes are rows, the ladder's stages are columns, as many as the ladder has, and each cell is an increment step. Every block opens a panel; the "Who moves it" bar and the bands sit above the period's work. A deliverable whose type allows several stages and that names none is a warning, not a guess. See `skills/stage-grid/CHANGELOG.md`.
- Delivery ontology 1.1.0, additive: `Stage` and `LadderStage`, with `Rung` and `LadderRung` kept as deprecated aliases; a flow's `stage_*` fields beside the deprecated `rung_*`; `stages` on `DeliverableType`; `stage` and `stage_reason` on `SizedDeliverable`; `CapabilityIncrement` (one lane's planned movement in one period), `IncrementStep` (one cell, derived) and `IncrementOutcome` (what others deliver that an increment counts on); optional `builds`, `band`, `moved_by` and `consumable` on a ladder row.

## quarter-planning [3.6.0] - 2026-10-01

A minor release: `--links` reaches more documents. Nothing it wrote before changes.

### Changed

- `--links` and `--links --check` cover every Markdown document under the quarter folder, subfolders included, not only those directly inside it. A link in an epic's own brief or deck, kept in a subfolder, now follows `siteUrl` like the plan documents do. Hidden folders, folders whose name starts with `_` (archives and partials), and `dist`, `build` and `node_modules` are left out. `references/links.md`, `docs/commands.md` and `docs/configuration.md` say so.

## quarter-planning [3.5.2] - 2026-09-30

A patch release with the bundle's new documentation. Nothing the skill reads or writes moved.

### Fixed

- `--budget` reported an epic with no `budget_points` as `records budget_points None`. It now says the epic `is given N points by the distribution but records no budget_points`, as the validation does, and points at `--apply`.
- `references/data-contract.md` said `slugPattern` has the named groups `y` and `q`; the default has `fy` and `q`. It now gives both the default and the test workspace's pattern, and says that `work_item.yaml` and `work_plan.yaml` must exist while `activity.yaml` is optional.
- `references/check-messages.md` quoted the planned-points message as `its deliverables sum to`; the script says `its products sum to`. Messages that come from a workspace's own checks, not from this skill's scripts, are now marked as such.

### Added

- `quarter.py --help` has a description and names the documentation.
- `SKILL.md` links the bundle's documentation.
- `docs/`: a quick start, run end to end on Windows in PowerShell and Git Bash; a page for the skill; concepts; a configuration reference covering every binding key with its type, default, precedence and an example; a command reference; troubleshooting keyed to every message the scripts print; and examples. The README gains install steps for any agent at workspace and user level, a short quick start and an index of the docs.

## quarter-planning [3.5.1] - 2026-09-30

A patch release: the skill's behaviour is unchanged, and nothing it reads or writes moved. `skills-ref`, the reference validator of the [Agent Skills specification](https://agentskills.io/specification), reported the skill valid before this release, but its `SKILL.md` was 479 lines and about 6,800 body tokens, over the specification's guidance of 5,000. It is now 345 lines and about 4,400.

### Changed

- Detail moved out of `SKILL.md` into files it links, one level deep, each read when its topic comes up: `references/validation-report.md` (what each section of the validation answers, what fails the run, and how `--apply` patches the file), `references/check-messages.md` (every check message and what to do), `references/approval-stages.md`, `references/framing.md`, `references/links.md`, `references/work-item-folders.md`, `references/optional-bindings.md` and `references/failure-modes.md`. The text moved unchanged apart from headings and a line of introduction; `SKILL.md` keeps a summary of each, with the rules an agent must not miss.
- `SKILL.md` said four optional keys opt in to something where its table listed six.

### Added

- CI runs `skills-ref validate` on each skill, pinned to a commit, and fails a `SKILL.md` over the specification's guidance of 500 lines or about 5,000 body tokens.
- The README has an Agent Skills conformance section: what conforming means here, and how to run the same checks locally. CONTRIBUTING lists `skills-ref validate`.

## quarter-planning [3.5.0] - 2026-09-29

### Added

- `bin/check.py`, the skill's post-install check, as DD-11 of AI-Assisted Work defines it. Run from the workspace root, it checks Python 3.11 or newer, PyYAML, and `[suite.quarter-planning]`: the six required paths declared, every declared path resolving (up to `{quarter}`, since only a run names the quarter), `slugPattern` compiling and capturing every field `quarterLabel` uses, and `approvalStages` and `tolerance` usable. Exit 0 when all is well, 1 with one line per problem, 2 for a usage or environment error. `tests/test_check.py` covers it. `SKILL.md` and `references/data-contract.md` mention it.

## Bundle

### Added

- `ontology/delivery.schema.json`, the delivery layer of DD-11's layered ontology, `pkg:generic/dermot-obrien/delivery-planning/delivery-ontology@1.0.0`. It builds on the work layer of AI-Assisted Work (`work-ontology ^1.0.0`) by `$ref` and `allOf` and redefines nothing: `Epic` is a WorkItem whose `work_item_level` is `epic` with the planning fields, `Story` an Activity with `site_route` and `request_ids`, `SizedDeliverable` the work layer's Deliverable with points and approval. It also describes the planning model files (`WorkItemFile`, `ActivityFile`, `WorkPlanFile`), the registers (`DeliverableType`, `Product`, `FeatureRequest`, `CalendarPeriod`, `PlanningAssumption`, `Allocation`, `LadderRung`), as `references/data-contract.md` describes them. A product belongs here; what a work item produces is the work layer's Deliverable. Additive only: programmes, milestones, gates, commitments and slips move here with AI-Assisted Architecture's next major version.
- `scripts/test_ontology.py` validates the module against every file of the test fixture, and against cases it must refuse. CI runs it, and runs the post-install check on the fixture workspace.
- `bundle.json`, the bundle manifest DD-11 defines: the skill, its purl, its requirements (none), its check, the ontology module and the modules it extends, and the marketplace as its `claude-plugin` adapter. CI validates it with `scripts/validate-bundle.mjs`. The validator, the bundle schema and the work layer are copies from AI-Assisted Work, in `scripts/` and `scripts/vendor/`, so CI needs no network.

## quarter-planning [3.4.0] - 2026-09-29

Extracted from AI-Assisted Work, where it was `skills/quarter-planning`, into this repository, so it can be installed and used without that framework. Its behaviour is unchanged. NOTICE records the source commit.

### Added

- `references/data-contract.md`: every binding, file and field the skill reads, required and optional, so any workspace can supply them, with or without a work-management framework.
- The repository is a Claude Code plugin marketplace, `delivery-planning`, holding one plugin per skill (`quarter-planning@delivery-planning`), so another plugin can depend on the skill by version.
- `scripts/validate-skills.mjs`, CI running it with the tests on Linux and Windows, a per-skill version check, a REUSE compliance check, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` and `SECURITY.md`.

### Changed

- Licensed as AI-Assisted Work licenses its skills: content under CC BY 4.0 and code under Apache-2.0, declared per file in `REUSE.toml`. `SKILL.md`'s `license` says so, and the skill directory carries `LICENSE`, both licence texts and `NOTICE`.
- `metadata.framework: aaw` is gone. `metadata.homepage` names this repository, `metadata.x-derived-from` names the source commit, and `metadata.x-skill-requires` is empty: the skill needs no other skill.
- "Epics from AAW work items" is now "Epics from work-item folders": reading `progress.yaml` through `workItemsDir` is described as one way to supply epics, with AI-Assisted Work as an example, not a requirement.
- Example quarter names in help text and descriptions are neutral (`fy30-q1`).
- Released under the per-skill tag `quarter-planning--v3.4.0`, as DD-11 of AI-Assisted Work sets out.
