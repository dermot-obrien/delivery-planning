<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Roadmap overlay

The capability increment is the construct drawn over a view of the architecture to show when each part is delivered. A plateau is what is in service at the end of a period. The increment is stored once, on the delivery side, as `CapabilityIncrement` in the delivery ontology. The plateau is `Plateau`, derived and never stored. This page is the contract a diagram generator reads. Delivery Planning does not generate draw.io.

## Records the generator reads

One `CapabilityIncrement` for each lane in each period:

| Field | Use on the overlay |
|---|---|
| `id` | The increment the annotation names |
| `lane` | The capability or capability area |
| `period` | Which period's layer, and which plateau |
| `flows` | `stage_from` and `stage_to` for the movement, and `stage_reached` when the flow records it. The old names `rung_from`, `rung_to` and `rung_reached` are read too |
| `element_ids` | The other elements the increment changes, beyond the lane itself. Optional |
| `closes_change_ids` | The changes between architecture states the increment closes. Optional. A generator can show each as closed from this period |
| `outcomes` | A delivered outcome puts the lane and `element_ids` into service. Status `delivered`, a status that starts with `delivered`, or a status that starts with `already delivered` |
| `epic_ids` | The epics that carry the increment. Not drawn on the views |

Where the architecture gives the lane a primary element of its own, that element is not on the increment. A generator reads it from the architecture's records and treats it as changed by the increment along with `element_ids`.

## The plateau

Group the increments by `period`. For each increment, the capability's stage at the end of the period is `stage_reached` on a flow, otherwise `stage_to`. When every such flow names the same stage, that is the capability's stage. When they name more than one, the stage is unset and each flow keeps its own.

The lane and `element_ids` are in service when an outcome has a delivered status, as above, or when a flow's stage is the text `in service`. A stage id on its own is not enough: the ladder is not stored on the increment. Until one of those is true, nothing from that increment is in service, and the capability is still listed at the stage it has reached.

The knowledge graph writes this reading as `meta.plateaus` when it builds, and draws `deliveredBy` from each element to the increment and `inPlateau` from each in-service id to the period. Those links are not stored on the elements. See [the graph map](../../skills/knowledge-graph/references/graph-map.md#derived-from-a-capability-increment).

A plateau is what the plan has reached. What the architecture intends at a point on the way is an architecture state, held with the architecture and named by `towards_state`; [Planning with Architecture Continuum](../architecture-continuum.md) says how the two are compared.

## Layers

For each period, a generator adds one drawing layer to each view it draws, for example a view by component, by platform and by lane.

On that layer, each element the period's increments change is annotated with the increment id, the stage the flow moves from, and the stage it moves to. The elements are the increment's `element_ids` and the lane, with its primary element where the architecture gives it one. `stage_reached` is included when the flow records it.

A roadmap view is built from the plateaus, one period at a time: each capability's stage, and what is in service. The knowledge graph writes it with `graph.mjs roadmap`. A capability that a period does not move keeps the stage its last increment left it at, so each period's table shows the whole plateau, not only what moved.

The model skill in [diagram-model](https://github.com/dermot-obrien/diagram-model) can read a Delivery table, one row per increment, and draws one Delivery layer, each mark carrying its increment's period. `delivery-view --period <period>` composes one period's view from that layer, and `delivery-view --by <period>` the plateau at the period's end. One layer with the period on each mark, rather than a layer per period, means a period's passing never moves a mark between layers.

The generator does not write the links back onto the elements. The increment remains the only store.
