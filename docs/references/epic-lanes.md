<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Epic lanes

An epic's lanes can be read from the use-case mapping, when the work item cites use cases and those use cases name capabilities. The mapping is not copied into this repository, and it is not stored a second time on the epic. When the mapping is absent, the epic's own `lane` stays as it is recorded.

## When the reading is produced

The work item cites use cases in `use_case_ids`, or in `use_cases` where a record uses that name. A cited use case names capabilities in `capability`, `capability_id`, `capabilities` or `capability_ids`.

The reading is produced only when at least one cited use case is present and names a capability. The lanes are those capabilities, in the order they are named. `meta.epicLanes` in the built graph is one entry per such epic, with `epic` and `lanes`. Selecting the epic or a named capability on the page shows it. `graph.mjs show` prints it too. A class view keeps an entry only when that epic is still in the view.

When none of the cited use cases are present, or none of them names a capability, no entry is written. The epic's own `lane` is not replaced, and it is not cleared.

## What is not stored here

The use-case mapping belongs to the workspace that holds the use cases, or to Architecture Continuum when that is where they are defined. This repository does not keep a copy of it. The graph reads the records the graph map already points at, at build time, and drops the reading when those records are not there.
