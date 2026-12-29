<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Changelog

## [0.4.2] - 2026-12-29

### Changed

- The graph map reference says a lane's primary element is read from the architecture, which this bundle now builds on, rather than from a framework above it. No behaviour changes.

## [0.4.1] - 2026-12-21

### Changed

- The platform reading describes `PL-NNN` as the skill's current default pattern. The delivery ontology still leaves a platform reference in the workspace's own form. Making the pattern a setting stays deferred.

## [0.4.0] - 2026-12-20

### Changed

- The optional cross-platform check reads `platformOrder` on the graph map, listed from the bottom up, which the installing repository supplies. Each entry is one platform id or an array of platform ids that form a group of equal rank; a platform may depend on platforms in its own entry or an earlier one, and only a dependency on a later entry warns. A plain list of ids still works. Its warning now says a dependency is ranked higher. `platformLayers`, the earlier name, is deprecated, takes the same form and is still read when `platformOrder` is absent.
- The class view examples use the delivery ontology's own classes, such as `delivery:Epic` with `delivery:Story` or `delivery:CapabilityIncrement`.
- The licence names one trademark, and the NOTICE is headed with this bundle's name.
- The references, the SKILL.md and the plateau reading name no higher framework's elements: a lane's primary element is the framework above's to read, and the licence's trademark notice names only AI-Assisted Work.
- The increment role's description matches the delivery ontology's capability increment.

## [0.3.0] - 2026-12-17

### Added

- `graph.mjs roadmap` writes the roadmap view from the plateaus: for each period, every capability moved in it or before it, at the stage its latest increment left it, and everything in service by the period's end. `--period` gives one period, `--out` writes Markdown and `--json` prints the reading. A capability a period does not move is carried forward. Nothing is stored.

## [0.2.3] - 2026-12-17

### Added

- `meta.platforms` is the platforms a period's capability increments touch, taken from a `PL-NNN` named on the increment or on a work item that carries it. The reading is empty when no platform is named. `onPlatform` is drawn from the increment to each platform.
- An optional `platformLayers` list on the graph map, from the lower layer to the higher, warns when an increment depends on a higher-layer platform. When the list is absent, the check is skipped. This skill does not store a layer order.
- A product's `platform` resolves to a platform when the value is `PL-NNN`, and `offeredBy` is drawn from the product to it. Any other text does not resolve.
- `meta.epicLanes` is an epic's lanes read from the use cases it cites, when those use cases name capabilities. When that mapping is absent, the epic's own lane stays as recorded.

## [0.2.2] - 2026-12-17

### Added

- `deliveredBy` and `inPlateau` are derived from each capability increment when the graph is built. `meta.plateaus` is the plateau reading: each capability's stage and what is in service at the end of the period. The page and `graph.mjs show` show it.

## [0.2.0] - 2026-10-18

### Added

- Class views: `graph.mjs build --classes <class,class>` draws only the records of those classes (and of classes that extend them) and the links between them, one lane per class, with the Classes tab to hide one. Named views go under `views` in the graph map and are built with `--view <name>`; `graph.mjs views` lists them. A view is written to `<out>/<name>/`, beside the whole graph. `gaps` and `show` take the same options.
- An identifier scheme may name a `class`, so records and stubs of one role can differ in class (architecture and solution building blocks, say).

### Changed

- A class view with no records exits 1 and writes nothing.

## [0.1.0] - 2026-10-03

### Added

- The `knowledge-graph` skill: a graph of a workspace's work and what it connects to, built from its own records and typed by its own ontology.
- A fixed vocabulary of roles, lanes and predicates (`assets/roles.json`) that a workspace maps its classes onto with SKOS mapping relations.
- The graph map (`references/graph-map.md`): sources in CSV, JSON or YAML, link fields, nested children, value nodes, identifier schemes, page links from a site's identifier manifest, and the opening view.
- `scripts/graph.mjs`: `build` (graph.json and a standalone index.html), `gaps` (identifiers with no record, records with no page) and `show`.
- The viewer: a lane-constrained force layout with a detail panel showing each node's class and its ontology description, role toggles, a gaps list, search, focus depth and `#focus=` deep links. d3 is inlined, so the page opens from disk.
- `scripts/check.mjs`, the post-install check, and `inputs.toml`, the `[suite.knowledge-graph]` bindings.
