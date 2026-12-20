<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Platform roadmap

A period can be read as the platforms its capability increments touch. The reading is generated in the knowledge graph, and only from data that is present. When no platform is named, the reading is empty. This page is the contract. Delivery Planning does not store a roadmap beside the increments, and it does not generate draw.io.

## What counts as a platform

The delivery ontology leaves a platform reference in the workspace's own form. The knowledge graph currently resolves a platform only when the value matches `PL-NNN`, the default pattern. Making that pattern a setting is deferred. The reading takes one from:

- `platform` on the capability increment, or `platform_id` where a record uses that name
- the same fields on a work item that carries the increment, either because the increment names it in `epic_ids`, or because the work item names the increment in `advances_increment_ids`

Any other text is not a platform id. It is left as recorded, and it does not appear in the reading.

## The reading

`meta.platforms` in the built graph is one entry per period that touches a platform, and under it one entry per platform, with the increment ids that touch it. `onPlatform` ("is on the platform") is drawn from the increment to each platform it touches. Selecting the period, the increment or the platform on the page shows the same reading. `graph.mjs show` prints it too. A class view keeps an entry only when that increment is still in the view.

The platforms themselves are not invented here. A platform id with no record is a stub, the same way any other missing target is.

## A dependency on a platform ranked higher

The check warns when an increment on one platform depends on a platform ranked higher in the platform order. A dependency is one hop: a `depends_on` or `depends_on_work_item_ids` entry that is a `PL-NNN`, or an increment or work item that entry names, when that record names a platform. The check does not walk further.

The check reads only the `depends_on` and `depends_on_work_item_ids` recorded on increments and work items. Those dependencies approximate the context map of the framework above, which states how platforms may depend on one another; they are not that map, and the check is no substitute for reading it there.

This repository does not store a platform order. The check reads an optional `platformOrder` list on the graph map, which the installing repository supplies from its own architecture. The list runs from the bottom up, and each entry is either one platform id or an array of platform ids that form a group of equal rank, such as `["PL-001", ["PL-002", "PL-003"], "PL-004"]`. A platform may depend on platforms in its own entry or an earlier one; only a dependency on a platform in a later entry warns. A plain list of platform ids still works, each id then being an entry of its own. A platform named in more than one entry keeps its first. When the list is absent, or names no platform id, the check is skipped. Do not invent an order for a real quarter. The example graph map does not carry one. `platformLayers`, the earlier name, is deprecated, takes the same form, and is still read when `platformOrder` is absent.

The warning is `INC-1 on PL-001 depends on PL-002, which is ranked higher`. It is a build warning. With `--strict` it fails the build, and without it the build still writes the graph.

## The product register

The product register is in this repository: `Product` in the delivery ontology, and the optional products CSV. Its `platform` field resolves to a platform when the value matches the default pattern `PL-NNN`. The graph draws `offeredBy` ("is offered by") from the product to that platform. Any other text does not resolve, and no link is drawn.
