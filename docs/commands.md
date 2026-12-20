<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Command reference

Every script in this repository, with every flag, checked against each script's `--help`. `<skills>` stands for the folder the skill is installed in, such as `.agents/skills`. Run the skill's scripts from anywhere inside the workspace; they find the bindings file by walking up from the working directory.

## What you ask the agent

An agent that has loaded `quarter-planning` works in one of the two modes its [`SKILL.md`](../skills/quarter-planning/SKILL.md) defines, and follows the flows that file names, running the scripts below. The skill's references describe each one.

| Mode | When | What the agent runs |
|---|---|---|
| Fluid AAW sanity check, the default | An AI-Assisted Work workspace (`.aaw-config.yaml` or `change/work-items/`, and no bindings file), with an optional `capacity.yaml`. `--sanity` selects it anywhere | `quarter.py --sanity [--quarter <label>]`, as [`references/sanity-check.md`](../skills/quarter-planning/references/sanity-check.md) describes |
| Formal register mode | A workspace with `[suite.quarter-planning]` in `.agents/skill-bindings.toml` | `quarter.py --quarter <slug>` and its action flags, as [`references/register-mode.md`](../skills/quarter-planning/references/register-mode.md) describes |

| Request | What the agent does |
|---|---|
| Sanity-check a quarter | Runs `quarter.py --sanity --quarter <label>`, reviews net capacity against committed and proposed deliverables, unsized items and the load per owner, and helps you move lower-priority deliverables to `draft` or the next quarter until what is committed fits. It never cuts scope itself |
| Size deliverables | Sets inline `points` on each deliverable in `progress.yaml`, or lets it inherit `base_story_points` from the optional `deliverables_register` |
| Commit deliverables | Once capacity fits and you confirm, sets `approval: approved` on the deliverables you chose. Only on your say-so |
| Run the formal register check | Runs `quarter.py --quarter <slug>`, the ten-section validation, or one of `--where`, `--budget`, `--apply`, `--cards`, `--links` and `--backlog` |
| Frame epics, advance approval stages or close a quarter | Follows [`references/framing-and-approvals.md`](../skills/quarter-planning/references/framing-and-approvals.md): records the lane and flows on the stage ladder, moves `approval` only on your say-so, and records `stage_reached` and `actual_points` at the close |
| Upgrade older planning files | Follows [`references/migrate.md`](../skills/quarter-planning/references/migrate.md) when `capacity.yaml` is behind `schema_version: 2` or legacy registers exist. It checks this before editing any planning file |
| Check the workspace | Runs `check.py` from the workspace root and interprets the output |

## `bin/quarter.py`

```text
python <skills>/quarter-planning/bin/quarter.py --sanity [--quarter QUARTER] [--workspace WORKSPACE]
       [--capacity CAPACITY] [--strict] [--json] [--include-done]
python <skills>/quarter-planning/bin/quarter.py --quarter QUARTER [--workspace WORKSPACE]
       [--where] [--budget] [--apply] [--cards] [--links] [--check] [--backlog]
```

| Flag | Help text | Notes |
|---|---|---|
| `-h`, `--help` | show this help message and exit | |
| `--quarter QUARTER` | quarter label or slug (e.g. Q2-FY27 in AAW mode, fy30-q1 in register mode) | Required in register mode, where it fills `{quarter}` in path bindings in the form slugPattern sets. With `--sanity`, leave it out to roll up every work item |
| `--sanity` | run the fluid AAW-native deliverables-vs-capacity sanity check | Reads the epics' `progress.yaml` and `capacity.yaml`; no register needed |
| `--capacity CAPACITY` | with --sanity, path to inputs-only capacity.yaml | Found by default as `capacity.yaml` or `change/planning/capacity.yaml` |
| `--strict` | with --sanity, exit 1 if committed deliverables exceed net capacity or are unsized | |
| `--json` | with --sanity, output structured JSON | |
| `--include-done` | with --sanity, include accepted deliverables and done/abandoned items | |
| `--workspace WORKSPACE` | where to start looking for .aaw-config.yaml or .agents/skill-bindings.toml | Defaults to the working directory |
| `--where` | print the resolved inputs and stop, without reading any of them | Runs even when keys are undeclared or paths missing, so it is the first thing to run when something is not found |
| `--budget` | print only the top-level budget and the ladder it comes down | Read only |
| `--apply` | write the derived budget_points onto the epics in work_item.yaml | Runs the validation, then patches `work_item.yaml` in place after copying it to `work_item.yaml.bak`. Keeps comments. Does not write epics read from a `progress.yaml` |
| `--cards` | write the epic cards and the stage grid to the cardsDir binding | Needs `cardsDir` |
| `--links` | point the epic and story links in the quarter folder documents at each record page: siteUrl plus the record site_route | Needs `siteUrl`. Rewrites the `*.md` files under `quarterDir`, subfolders included, except hidden and `_` folders, `dist`, `build` and `node_modules` |
| `--check` | with --cards or --links, write nothing and exit non-zero if stale | Only with `--cards` or `--links` |
| `--backlog` | print each product's feature requests ranked by WSJF, with their epic and stories, and stop. Needs the requests binding | Reads nothing about capacity |

With no action flag, it prints the validation, sections 1 to 10 as they apply.

Which flag wins, when several are given: `--sanity`, then `--where`, then `--backlog`, then `--cards`, then `--links`, then `--budget`, then the validation (with `--apply` if given). `--sanity` ignores the register-mode flags. Without `--sanity`, a workspace with no bindings file that holds `.aaw-config.yaml` or `change/work-items/` runs the sanity check after `--where`, ahead of the register-mode flags. `--cards` and `--links` together is refused, as is `--check` without either.

Exit codes:

| Code | Means |
|---|---|
| 0 | Passed. Warnings may have been printed. For `--apply`, the budgets were written or nothing needed writing |
| 1 | The validation or `--budget` found errors, or `--cards --check` or `--links --check` found stale files |
| 2 | A usage error, an undeclared required key, a bound path that does not exist, no quarter folder, or an action whose binding is not declared |

Examples:

```bash
python .agents/skills/quarter-planning/bin/quarter.py --quarter 2027-q1 --where
python .agents/skills/quarter-planning/bin/quarter.py --quarter 2027-q1 --budget
python .agents/skills/quarter-planning/bin/quarter.py --quarter 2027-q1
python .agents/skills/quarter-planning/bin/quarter.py --quarter 2027-q1 --apply
python .agents/skills/quarter-planning/bin/quarter.py --quarter 2027-q1 --cards --check
python .agents/skills/quarter-planning/bin/quarter.py --quarter 2027-q1 --links
python .agents/skills/quarter-planning/bin/quarter.py --quarter 2027-q1 --backlog
python .agents/skills/quarter-planning/bin/quarter.py --quarter 2027-q1 --workspace ../my-plan
```

## `bin/check.py`

The post-install check, as DD-11 of AI-Assisted Work defines one. Run it from the workspace root after installing, and after changing the bindings.

```text
python <skills>/quarter-planning/bin/check.py
python <skills>/quarter-planning/bin/check.py --help
```

It takes no other arguments. It checks Python 3.11 or newer and PyYAML, then one of two modes. In AAW mode, when no bindings file is found at or above the working directory and the working directory holds `.aaw-config.yaml` or `change/work-items/`, it checks the work items folder, any deliverables register `.aaw-config.yaml` names, and whether a `capacity.yaml` is found and on the current `schema_version`. In register mode it checks `[suite.quarter-planning]`: the six required paths declared, every declared path resolving (up to `{quarter}`), `slugPattern` compiling and capturing every field `quarterLabel` uses, `approvalStages` not empty and `tolerance` a number. It opens no register and needs no quarter.

| Code | Means |
|---|---|
| 0 | `quarter-planning: ok` in register mode, or `quarter-planning: ok (AAW mode)` in AAW mode, possibly after lines starting `warning:` |
| 1 | One line per problem |
| 2 | Python older than 3.11, or an argument it does not take |

`SKILL_DIR` sets the skill's folder when the script is run from somewhere unusual; see [Configuration](configuration.md#environment).

## `knowledge-graph/scripts/graph.mjs`

Run from the workspace root. `--map` and `--out` default to `map` and `out` in `[suite.knowledge-graph]`.

| Command | What it does |
|---|---|
| `graph.mjs build [--map file] [--out dir] [--json] [--strict]` | Writes `graph.json` and `index.html`, including `meta.plateaus`, `meta.platforms` and `meta.epicLanes` read from the records. `--json` skips the page; `--strict` exits 1 on a build warning |
| `graph.mjs gaps [--map file] [--json]` | Lists identifiers referred to with no record, and records with no page. Exits 1 when there are any |
| `graph.mjs show <id> [--map file]` | Prints one node and its links |
| `graph.mjs views [--map file]` | Lists the class views the map names |
| `graph.mjs roadmap [--map file] [--period P] [--out file.md] [--json]` | Writes the roadmap view from the plateaus: for each period, every capability moved in it or before it, at the stage its latest increment left it. `--period` gives one period, `--out` writes Markdown, `--json` prints the reading |
| any command with `--classes <class,class>` | A class view: only records of those classes, or of classes that extend them, and the links between them. `build` writes it to `<out>/<classes>/`, such as `epic-story` |
| any command with `--view <name>` | The class view the map names under `views`. `build` writes it to `<out>/<name>/` |

A class view with no records exits 1 and writes nothing. Exit 2 is a usage error, an unknown view or a missing map.

## `knowledge-graph/scripts/check.mjs`

```text
node <skills>/knowledge-graph/scripts/check.mjs
```

The post-install check. Run from the workspace root; it takes no arguments and writes nothing. It checks that `[suite.knowledge-graph]` binds a `map` that exists, and that the map builds without warnings: every source is found and readable and every mapped class is in the bound ontology. Gaps in the records are not failures here; `graph.mjs gaps` reports them. Exit 0 prints `knowledge-graph: N nodes, M links from <map>`; exit 1 prints one line per problem.

## `stage-grid/scripts/stage-grid.mjs`

```text
node <skills>/stage-grid/scripts/stage-grid.mjs build|show [--quarter slug] [--graph file] [--config file] [--ladder file] [--out dir] [--strict]
```

`build` writes the period's stage grid as a single-page app; `show` prints the grid as text, for review. The options override `[suite.stage-grid]`. `--strict` exits 1 on a warning.

## `stage-grid/scripts/check.mjs`

```text
node <skills>/stage-grid/scripts/check.mjs [--help]
```

The post-install check. Run from the workspace root; it writes nothing. It checks that `[suite.stage-grid]` binds a `graph` and a `config`. When none of `graph`, `config` and `ladder` carries `{quarter}`, it also checks that each bound file exists and that the grid builds without warnings; a binding with `{quarter}` is checked for shape only, since the quarter is chosen per run. Exit 0 prints `stage-grid: ok`; exit 1 prints one line per problem. `--help` prints the usage and exits 0.

## `ontology/scripts/ontology.mjs`

```text
node <skills>/ontology/scripts/ontology.mjs modules | classes [--prefix p] | show <class> | check  [--module file]... [--json]
```

`modules` lists the bound modules, their prefixes and versions; `classes` every class, as prefix:Name and IRI; `show` one class with what it extends and its links; `check` that every `$ref` resolves to a bound module and class. `--module` reads the given modules instead of the bound ones, and is repeatable. `--prefix` has two forms, and is repeatable: `--prefix p` with `classes` lists only the classes of prefix `p`, and `--prefix p=iri`, with any command, adds the prefix `p` for the module whose id is `iri`, as `prefixes` in `[suite.ontology]` does. `--json` prints machine-readable output. With no command, or `--help`, it prints the usage. Exit 0 is done, 1 is problems found, and 2 is a usage error or no modules bound.

## `ontology/scripts/check.mjs`

```text
node <skills>/ontology/scripts/check.mjs
```

The post-install check. Run from the workspace root; it takes no arguments and writes nothing. It checks that `[suite.ontology]` binds at least one module, that every bound module exists and has an `$id`, and that every `$ref` resolves to a bound module and class. Exit 0 prints `ontology: N modules, M classes, every $ref resolves`; exit 1 prints one line per problem.

## `register-sync`

Run from the workspace root (`<skill>` is `skills/register-sync` or `.agents/skills/register-sync`), or name it with `--root`. Auto-detects `deliverables.yaml` / `WI-*/progress.yaml` and `capacity.yaml`, or reads `.register-sync.yaml`.

| Command | What it does |
|---|---|
| `python <skill>/bin/sync.py export [--register name] [--json] [--bom] [--force]` | Projects YAML master to CSV and records `.sync-state.json` baseline. `--force` overwrites a CSV that has unsynced edits |
| `python <skill>/bin/sync.py status [--register name] [--json]` | Read-only 3-way drift check in both directions (exits `0` in sync, `1` drift, `2` conflicts/errors) |
| `python <skill>/bin/sync.py sync [--register name] [--json] [--apply] [--prefer yaml\|csv] [--allow-delete] [--bom]` | Dry-run preview (default) or safe bidirectional sync (`--apply`), preserving untouched nested YAML fields |
| `python <skill>/bin/check.py` | Post-install check for Python 3.11+, PyYAML and valid `.register-sync.yaml` |

Every `sync.py` command also takes these, before or after the command name:

| Option | Means |
|---|---|
| `--root ROOT` | The workspace root. Default: the working directory |
| `--config CONFIG` | The mapping file. Default: `<root>/.register-sync.yaml` |
| `--register REGISTER` | Operate on one named register only |
| `--json` | Emit JSON output |

## Repository scripts

For contributors, run from the repository root. CI runs all of them.

| Command | What it does |
|---|---|
| `python -m unittest discover -s tests/quarter-planning` | The `quarter-planning` tests: fluid AAW sanity checks plus full register-mode fixture tests under [`tests/quarter-planning/fixture/`](../tests/quarter-planning/fixture) |
| `python -m unittest discover -s tests/register-sync` | The `register-sync` three-way YAML <-> CSV tests |
| `node scripts/validate-skills.mjs [skillsRoot]` | Checks every `<skillsRoot>/<name>/SKILL.md` against the Agent Skills specification, and that relative links resolve. `skillsRoot` defaults to `./skills`. `-h` or `--help` prints the usage and exits 0; an unknown option prints it and exits 2. Exit 1 is errors found |
| `node scripts/validate-bundle.mjs [bundleDir ...]` | Validates `bundle.json` against the bundle schema and the skills it names |
| `node scripts/validate-bundle.mjs --instance <file.json> --schema <$id or file>[#pointer]` | Validates one JSON file against a schema, or one definition in it |
| `node scripts/validate-bundle.mjs --run-checks <workspace> [--skills <dir>] [bundleDir]` | Runs each skill's post-install check in `<workspace>`, as an installer would |
| `node scripts/validate-bundle.mjs ... --schemas <dir>` | In any form, loads more schemas by `$id`. Repeatable |
| `node scripts/validate-bundle.mjs --help` | Prints the usage above |
| `node scripts/tag-skill-releases.mjs [--create \| --push] [--root <dir>]` | Prints each skill whose current version has no `<skill>--v<version>` tag. `--create` writes the missing annotated tags. `--push` writes them and pushes each new tag. Exit 1 when a version disagrees or `CHANGELOG.md` has no heading for that version. The Release workflow runs `--push` on `main` |
| `node --test scripts/test-tag-skill-releases.mjs` | The skill-release tagger |
| `node --test skills/ontology/tests/ontology.test.mjs skills/knowledge-graph/tests/graph.test.mjs` | The ontology and knowledge-graph tests, including class views |
| `node --test skills/stage-grid/tests/stage-grid.test.mjs` | The stage-grid tests |
| `node ../../../ontology/scripts/check.mjs` and `node ../../scripts/check.mjs`, from `skills/knowledge-graph/examples/workspace/` | The `ontology` and `knowledge-graph` post-install checks on the worked example, before CI builds its graph, views and roadmap |
| `node ../../scripts/check.mjs`, from `skills/stage-grid/examples/workspace/` and from `skills/stage-grid/examples/harbourline/` | The `stage-grid` post-install check on each worked example, before CI builds its grid |
| `python scripts/test_ontology.py` | Validates `ontology/delivery.schema.json` against every file of the test fixture, and against cases it must refuse. Takes no arguments |
| `skills-ref validate skills/<skill>` | The specification's reference validator, run for each of the five skills. Install it as the [README](../README.md#agent-skills-conformance) says; on Windows set `PYTHONUTF8=1` first |

CI also checks that each `SKILL.md` is at most 500 lines and about 5,000 body tokens, that each skill's version agrees with `.claude-plugin/marketplace.json`, and REUSE compliance. See [`.github/workflows/ci.yml`](../.github/workflows/ci.yml).
