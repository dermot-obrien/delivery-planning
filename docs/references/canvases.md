<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Canvases

A use case lean canvas and a capability area canvas are generated from [Architecture Continuum](https://github.com/dermot-obrien/architecture-continuum). They are not stored in this repository, and this repository does not generate draw.io. This page says what each canvas reads, so a generator and a reader agree.

Neither canvas reads a value stream. This repository does not define value streams, and the canvases do not require one.

## Use case lean canvas

One canvas per use case. It reads that use case from the continuum:

| Reading | Taken from |
|---|---|
| The use case | its id and name |
| The capabilities it names | `capability`, `capability_id`, `capabilities` or `capability_ids` |
| The building blocks a step needs | `steps[].needs`, each an `ABB-NNN` |

It does not read a second copy of the use-case mapping. The same fields are what an epic's lanes are read from, when a work item cites the use case. See [epic lanes](epic-lanes.md).

## Capability area canvas

One canvas per capability area. It reads the area from the continuum:

| Reading | Taken from |
|---|---|
| The area | its id and name |
| The groups in the area | the groups the area names |
| The capabilities | the capabilities in those groups |
| The primary architecture building block | the primary `ABB-NNN` of each capability, from the catalogue |

When a planning period is in view, the canvas also reads that period's delivery readings: the plateau, from [the roadmap overlay](roadmap-overlay.md), and the platforms the period touches, from [the platform roadmap](platform-roadmap.md). Those readings are generated where they are defined. The canvas does not store a second copy of the use-case mapping, the plateau or the platform reading.
