<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# The graph map

A graph map is one JSON file in the workspace. Paths in it are relative to the map. A worked example is [examples/workspace/graph-map.json](../examples/workspace/graph-map.json).

## title

The page's title.

## roles

Which class of the workspace's ontology plays each role the graph lays out. Keys are role ids from [assets/roles.json](../assets/roles.json). Each value takes one SKOS mapping relation and an optional note:

| Relation | Use when |
|---|---|
| `exactMatch` | The class is exactly what the role means |
| `closeMatch` | Near enough to stand in, with a known difference. Say what in `note` |
| `broadMatch` | The class is wider than the role, so only some of its instances play it |
| `narrowMatch` | The class is narrower; other classes play the role too |

A role with no class has only a `note`, for example `{"note": "the quarter label on each epic; no class yet"}`. Such a role still works; it is shown as not mapped, which is a prompt to add the class.

The class is written as the ontology skill accepts it: `delivery:Epic`, a bare `Epic`, or a full IRI. `prefixes` at the top of the map adds prefixes for this map. A class the bound ontology does not define is a build warning.

`ontology.modules` lists module files for a workspace that has not bound `[suite.ontology]`.

## sources

A list. Each entry reads one file of records:

| Key | Meaning |
|---|---|
| `file` | CSV, JSON or YAML, by extension or `format` |
| `select` | Dotted path to the list of records in the file, such as `work_item` or `data.items` |
| `where` | Only records whose fields equal these values: `{"work_item_level": "epic"}`, a list of allowed values, or `"*"` for present |
| `role` | The role these records play. Without it, the role is guessed from `idSchemes`, else `other` |
| `class` | The class, when it differs from the role's mapping (capability areas playing the capability role, say). Without it, a matching identifier scheme's `class` for the same role, else the role's mapping |
| `id` | The identifier field. Default `id` |
| `label` | A field, or a template such as `"{id} {name}"`. Default `title`, then `name` |
| `url` | A field holding the record's page, absolute or relative to the site base |
| `props` | Fields shown in the detail panel, or `"*"` for every simple field. `"name=path"` takes a value from deeper in the record: `"key=external_refs[system=jira].external_id"`, where `[k=v]` picks the first list item whose `k` is `v` |
| `links` | Fields that refer to other records (below) |
| `children` | Records nested in each record, such as an epic's deliverables. Each takes the same keys plus `parent: {"p": "produces"}` for the edge from the parent |

A record seen in two sources is one node; the later source adds fields.

### links

| Key | Meaning |
|---|---|
| `field` | The field. A list, a single value, or a delimited string with `split` |
| `p` | The predicate, from `predicates` in roles.json or the map's own `predicates` |
| `reverse` | Draw the edge from the target to this record |
| `create` | Make a node from the value itself when no record has that id. For values that are things in their own right but have no register, such as a quarter's label |
| `role` | The role of a target with no record, when `idSchemes` cannot tell |

A target with no record and no `create` becomes a stub: drawn dashed, listed under Gaps, counted by `graph.mjs gaps`.

## idSchemes

How to tell an identifier's role from its shape. Either inline:

```json
"idSchemes": {"schemes": [{"pattern": "^EP-[0-9]+$", "role": "epic"}]}
```

A scheme may add `class`, for identifiers of one role but different classes: `{"pattern": "^D[0-9]+$", "role": "deliverable", "class": "delivery:BacklogDeliverable"}` types a deliverable from the deliverables backlog, and a stub of one, apart from an epic's sized deliverable. It applies only when the record's role is the scheme's role.

Or from a register: `{"file": "identifier-schemes.csv", "prefixColumn": "prefix", "patternColumn": "pattern", "roles": {"EP": "epic", "PAT": "pattern"}}`. The first matching pattern wins.

## links

| Key | Meaning |
|---|---|
| `manifest` | A site's identifier manifest, `{"base_url": ..., "ids": {"PAT-001": "patterns/pat-001/"}}`. The cross-reference skill's `id/index.json` is one |
| `baseUrl` | The base for relative pages. Overrides the manifest's `base_url`, for a local preview |
| `expectPages` | Roles whose records should have a page. Only these count as gaps when they have none; a record of any other role simply has no link. Default: every role but period, party and other |

## view

| Key | Meaning |
|---|---|
| `focus` | The identifier the page opens on. Without it, everything is shown |
| `depth` | Hops from the focus, 0 for everything. Default 2 |
| `hide` | Roles hidden until ticked in the Roles tab |

## views

Named class views, built with `graph.mjs build --view <name>`. Each shows the records of its classes and the links between them, one lane per class:

```json
"views": {
  "epic-increment": {"title": "Which epics advance which capability increments", "classes": ["delivery:Epic", "delivery:CapabilityIncrement"]},
  "delivery": {"classes": ["delivery:Epic", "delivery:Story"], "focus": "EP-901", "depth": 1}
}
```

| Key | Meaning |
|---|---|
| `classes` | The classes, as the ontology skill accepts them. A record is shown when its class is one of these or extends one |
| `title` | The page's title. Default: the map's title and the classes' names |
| `focus`, `depth`, `hide` | As in `view`. Default: everything shown |

`graph.mjs build --classes a,b` builds the same thing without naming it. Only links directly between two shown records are drawn; a link through a record of another class is not.

## predicates

Extra predicates and how to read them: `{"funds": "is funded by"}`.

`deliveredBy` ("is delivered by"), `inPlateau` ("is in the plateau of"), `onPlatform` ("is on the platform") and `offeredBy` ("is offered by") are already in the vocabulary. The build derives them. A map does not list the fields, and the links are not stored on the record.

## Derived from a capability increment

The capability increment is stored once, on the delivery side. It is the construct a framework above this one overlays on its own views. A plateau is what is in service at the end of a period, and it is read from the increments of that period. There is no second store.

From each record whose role is `increment`:

| Reading | Taken from | Drawn as |
|---|---|---|
| What the increment changes, beyond the lane itself | `element_ids` | `deliveredBy`, from the element to the increment |
| The capability | `lane`, or `capability_id` where a record uses that name | the capability on the plateau |
| The stage at the end of the period | `stage_reached` on each flow, otherwise `stage_to` (the old `rung_reached` and `rung_to` are read too) | `stage` when every flow names the same one, otherwise `flows` |
| What is in service | the lane and `element_ids`, when an outcome status is `delivered`, starts with `delivered`, or starts with `already delivered`, or when a flow's stage is the text `in service` | `inPlateau`, from each of those ids to the period |

A stage id on its own, such as `R6`, is not treated as in service. The ladder that would name that stage is not part of the increment. A primary element that a framework above this one gives the lane is not copied onto the increment. It stays in that framework's records.

`meta.plateaus` in the built graph is this reading: one entry per period, and under it one entry per increment, with `capability`, `increment`, `stage`, `flows` and `in_service`. Selecting the period, the increment or an in-service id on the page shows the same reading. `graph.mjs show` prints it too. A class view keeps a plateau entry only when that increment is in the view.

The same records are what a diagram generator reads. This skill does not write draw.io. The contract is [the roadmap overlay](../../../docs/references/roadmap-overlay.md).

## Platforms a period touches

`meta.platforms` is the platforms a period's capability increments touch. The delivery ontology leaves a platform reference in the workspace's own form. This skill currently resolves a platform only when the value matches `PL-NNN`, the default pattern, named on the increment (`platform`, or `platform_id` where a record uses that name) or on a work item that carries it. When no platform is named, the reading is empty. `onPlatform` is drawn from the increment to each platform. A class view keeps an entry only when that increment is in the view. The contract is [the platform roadmap](../../../docs/references/platform-roadmap.md).

`platformOrder` on the map is optional. It lists platforms from the bottom up, and each entry is either one platform id or an array of platform ids that form a group of equal rank: `["PL-001", ["PL-002", "PL-003"], "PL-004"]`. A platform may depend on platforms in its own entry or an earlier one. When the list is present, the build warns if an increment on one platform depends on a platform in a later entry. A plain list of platform ids still works, each id being an entry of its own, and a platform named in more than one entry keeps its first. When it is absent, that check is skipped. This skill does not store a platform order; the installing repository supplies one from its own architecture. Do not invent one for a real quarter. `platformLayers`, the earlier name, is deprecated, takes the same form, and is still read when `platformOrder` is absent.

A product's `platform` field resolves to a platform when the value matches the default pattern `PL-NNN`. `offeredBy` is drawn from the product to that platform. Any other text does not resolve.

## Lanes read from use cases

`meta.epicLanes` is an epic's lanes read from the use cases it cites, when those use cases are present and name capabilities. The mapping is not copied onto the epic. When it is absent, no entry is written and the epic's own lane stays on the record. `meta.lanes` remains the layout lanes (Why, What, When, Delivery, Design), or one lane per class in a class view. The contract is [epic lanes](../../../docs/references/epic-lanes.md).
