<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Using Delivery Planning with Architecture Continuum

[Architecture Continuum](https://github.com/dermot-obrien/architecture-continuum) defines capabilities, building blocks, decisions and patterns, and derives how far each capability has been defined and built as a stage on its definition ladder. Delivery Planning plans a period of the work that moves capabilities up a ladder. Used together, a quarter's epics are framed against the continuum's own stages, and what an epic reached is read from the artefacts rather than estimated.

Neither bundle needs the other. This page is only the binding between them. The continuum's side of the same seam is its [AAW work seam standard](https://github.com/dermot-obrien/architecture-continuum/blob/main/standards/aaw-work-seam.md#planning-deliverables-and-definition-stages).

## Bind the continuum's ladder

The continuum ships its ladder as `standards/capabilities/definition-ladder.csv`, with the columns `stage, name, description` that `quarter-planning` reads, from `R0` Unrecognised to `R6` In service. Bind that file, or the workspace's governed copy of it, as `ladder`:

```toml
[suite.quarter-planning]
ladder = "../architecture/standards/capabilities/definition-ladder.csv"
```

`stage-grid` can take its columns from the same file. The continuum's ladder carries no `band` or `moved_by`, so set them in the grid's `stages`, which overrides fields of the stage with the same `id`. The ladder's descriptions give the split: architecture moves a capability to `R4` Buildable, and `R5` Proven and `R6` In service are received from implementation.

## Frame each epic from the derived stage

- `lane` is the capability, or the capability area, the epic advances.
- Each entry in `flows` is one of the capability's declared flows. Take `stage_from` from the continuum's derived stage, `python <skills>/architecture/bin/stage.py --json` (the `/architecture stage` flow), not from the stage the capability document records, because a recorded stage can claim more than the evidence.
- `stage_to` is the stage the epic commits to. Section 8 fails one the ladder does not name, or one below `stage_from`.
- At close, `stage_reached` is the derived stage then. A stage the tool did not derive is a claim, not a result.

## Cite outcome measures as criteria

The continuum states each outcome's measures with ids of the form `OC-NNN-Mn`. Put the measures an epic advances in its `advances_criterion_ids`, so a plan line can be read back to the outcome it serves. An empty list is reported, not failed.

## Name the artefact kind in the register

Each deliverable type in the register produces one kind of continuum artefact, and the kind says which stage it can evidence. List those stages in the register's `stages` column:

| Deliverable type produces | Stages it can evidence |
|---|---|
| A capability document (`CAP-NNN`) | `R1` |
| ABBs (`ABB-NNN`) and considerations (`CN-NNN`) | `R2` |
| Decision records (`DR-NNN`) and a logical pattern | `R3` |
| SBBs (`SBB-NNN`), a physical pattern and its cost model | `R4` |
| Implementation evidence linked from the pattern | `R5` |
| A runbook and a measure reported against the outcome | `R6` |

The names of the deliverable types stay the workspace's own. With this in place, section 8 warns when a target stage has no product that can evidence it.

## See the building blocks

`knowledge-graph` can draw a class view of only the architecture and solution building blocks and the links between them, which is a quick check that a lane's ABBs are realised before an epic targets `R4`.

## Overlay the capability increment

The capability increment is the construct overlaid on the architecture views. A plateau is what is in service at the end of a period, read from the increments of that period and not stored beside them. Optional `element_ids` on the increment name the building blocks, services and contexts it changes beyond the lane's primary architecture building block. The primary block stays in the catalogue.

The knowledge graph derives `deliveredBy` and `inPlateau` from those increments. The contract a diagram generator reads, one layer per period on the component, platform and capability views, and a roadmap view from the plateaus, is the [roadmap overlay](references/roadmap-overlay.md). This repository does not generate draw.io.

## Read the platforms a period touches

A period can be read as the platforms its capability increments touch, when an increment or its work item names a platform `PL-NNN`. The knowledge graph writes that reading, and only from data that is present. When no platform is named, the reading is empty. A check warns when one platform's increment depends on a higher-layer platform, against an optional layer order on the graph map. This repository does not store a layer order, and the check is skipped when the order is absent. The contract is the [platform roadmap](references/platform-roadmap.md).

## Read an epic's lanes from the use cases it cites

An epic's lanes can be read from the use-case mapping when the work item cites use cases and those use cases name capabilities. The mapping is not copied here. When it is absent, the epic's own lane stays as recorded. The contract is [epic lanes](references/epic-lanes.md).

## Canvases generated in the continuum

A use case lean canvas and a capability area canvas are generated from Architecture Continuum. They are not stored here. The contract for what each canvas reads is [canvases](references/canvases.md). This repository does not generate draw.io.
