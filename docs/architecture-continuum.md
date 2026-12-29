<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Planning with Architecture Continuum

[Architecture Continuum](https://github.com/dermot-obrien/architecture-continuum) describes an architecture: its products, capabilities, building blocks and services, the state it is in now, the states it is going to, and what changes between them. Delivery Planning says which of those changes happen in which period, and with what work.

The dependency runs one way. Delivery Planning builds on the continuum and on [AI-Assisted Work](https://github.com/dermot-obrien/ai-assisted-work), and neither of those knows anything of it or of the other. Nothing on an architecture page names a plan, so every link between the two is a field here.

Using the continuum is optional. `quarter-planning` and the other skills work with lanes, platforms and elements named in a workspace's own form, and this page applies only to a workspace whose architecture is on the continuum.

## Who holds what

| Architecture Continuum | Delivery Planning |
|---|---|
| The current, transitional and target states, in order, without dates | The roadmap: which changes happen in which period |
| The changes between states, at any level, products and capabilities included | Capability increments, each naming the changes it closes |
| Which changes must come before others | Epics, capacity, budget and progress |
| What a product, a capability and a team are | Feature requests against a product, and a team's capacity, pointing at those definitions |

TOGAF makes the Architecture Roadmap an architecture deliverable. Here it is a planning one, because it changes whenever capacity or priority does. The reasoning is in the continuum's [Architecture State Standard](https://github.com/dermot-obrien/architecture-continuum/blob/main/standard/states/standard-architecture-state.md).

## Close changes with increments

A state on the continuum (`AST-NNN`) lists its changes, `AST-NNN-C<n>`, each an element added, changed or removed. An increment names the ones it closes:

```yaml
id: CI-2027-Q1-CAP-021
lane: CAP-021
period: 2027-Q1
platform: PL-003
epic_ids: [WI-010]
closes_change_ids: [AST-002-C1, AST-002-C2]
towards_state: AST-002
element_ids: [ABB-012]
```

1. A change is closed by one increment. Work spread over several periods closes it in the last of them.
2. `after` on a change is a rule for the plan: the change it names closes in the same period or an earlier one.
3. A change that no increment closes is not planned yet. A change that every increment has closed, in every state up to the target, means the target is reached.
4. A plateau here is what the plan has put into service by the end of a period, read from the increments. An architecture state is what the architecture intends. Compare the two; neither replaces the other. A plateau with only some of a state's changes in it is work in progress, not a new state.

No skill checks rules 1 to 3 yet; they are for the planner to hold.

## Use the architecture profiles

The delivery ontology carries four optional profiles. Each adds typed links to a type this bundle or AI-Assisted Work already has, and changes nothing else about it.

| Profile | Adds to | Links |
|---|---|---|
| `ArchitectureWork` | A work item, or an epic | `advances_criterion_ids` as outcome measures, `platform`, `context_ids`, `changes_published_language`, `evidence_control_ids` |
| `ArchitectureActivity` | An activity | `capability`, `architecture_building_block`, `solution_building_block`, `deployable_unit_ids`, `enforcement_control_ids`, `control_ids` |
| `ArchitectureDeliverable` | A deliverable | `artefact_kind` and `artefact_ids`, what it produced or revised |
| `ArchitectureIncrement` | A capability increment | `lane` as a capability or area, `platform` as `PL-NNN`, `element_ids` and `depends_on` as artefact identifiers |

They were in the continuum's own ontology until its version 4.0.0, and keep their names and fields, so no record changes. A workspace's ontology that names one now takes it from `pkg:generic/dermot-obrien/delivery-planning/delivery-ontology`.

A row of the product register may name the product it plans for with `product_id: PRD-NNN`. What the product is, offers and depends on is read from its page there. `Team` is the continuum's type; its capacity is read here from its members' allocations.

## Bind the continuum's ladder

The continuum ships its definition ladder as `standard/capabilities/definition-ladder.csv`, with the columns `stage, name, description` that `quarter-planning` reads, from `R0` Unrecognised to `R6` In service. Bind that file, or the workspace's governed copy of it, as `ladder`:

```toml
[suite.quarter-planning]
ladder = "../architecture/standard/capabilities/definition-ladder.csv"
```

`stage-grid` can take its columns from the same file. The ladder carries no `band` or `moved_by`, so set them in the grid's `stages`, which overrides fields of the stage with the same `id`. The descriptions give the split: architecture moves a capability to `R4` Buildable, and `R5` Proven and `R6` In service come back from implementation.

## Frame each epic from the derived stage

- `lane` is the capability, or the capability area, the epic advances.
- Each entry in `flows` is one of the capability's declared flows. Take `stage_from` from the stage the continuum derives, `python <skills>/architecture/bin/stage.py --json` (the `/architecture stage` flow), not from the stage the capability document records, because a recorded stage can claim more than the evidence.
- `stage_to` is the stage the epic commits to. The sanity check fails one the ladder does not name, or one below `stage_from`.
- The artefact `/architecture stage` names as blocking the next stage is the first deliverable the epic needs.
- At close, `stage_reached` is the derived stage then. A stage the tool did not derive is a claim, not a result.

## Cite outcome measures as criteria

The continuum states each outcome's measures with ids of the form `OC-NNN-M<n>`. Put the measures an epic advances in its `advances_criterion_ids`, so a plan line can be read back to the outcome it serves. An empty list is reported, not failed.

## Name the stages in the register

Each deliverable type in the register produces one kind of artefact, and the kind says which stage it can evidence. The continuum's [Planning and delivering an architecture](https://github.com/dermot-obrien/architecture-continuum/blob/main/guidance/how-to/planning-and-delivery.md#which-stage-a-deliverable-can-evidence) has the mapping. List those stages in the register's `stages` column. The names of the deliverable types stay the workspace's own. With this in place, the sanity check warns when a target stage has no deliverable that can evidence it.

## Draw a plan over the architecture

The [roadmap overlay](references/roadmap-overlay.md) is the contract for drawing increments over a component, platform or capability view. The [platform roadmap](references/platform-roadmap.md) reads the platforms a period touches: give the graph map a `platformOrder` with one array per band, lowest first, each holding that band's platforms. [Epic lanes](references/epic-lanes.md) are read from the use cases an epic cites: bind `requires_capabilities`, the field the continuum's use case has.
