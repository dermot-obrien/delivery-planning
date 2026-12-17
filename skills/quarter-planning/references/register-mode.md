# Formal Register Mode (Optional)

Load this reference only when the workspace declares `[suite.quarter-planning]` in `.agents/skill-bindings.toml` with the six classic bindings (`basis`, `calendar`, `resourcing`, `sources`, `register`, `quarterDir`).

## Commands

```bash
python <skill>/bin/quarter.py --quarter <slug> --where           # resolve bindings without reading
python <skill>/bin/quarter.py --quarter <slug> --budget          # top-down budget ladder only
python <skill>/bin/quarter.py --quarter <slug> [--apply]         # full 10-section check (--apply patches budget_points in work_item.yaml)
python <skill>/bin/quarter.py --quarter <slug> --cards [--check] # generate or check epic cards and stage grid (needs cardsDir)
python <skill>/bin/quarter.py --quarter <slug> --links [--check] # update or check site reference links (needs siteUrl)
python <skill>/bin/quarter.py --quarter <slug> --backlog         # WSJF feature requests by product (needs requests)
```

## Two-stage top-down model

- Stage 1 (budget): `calendar`, `basis` and `resourcing` derive each person's capacity (`src/capacity.py`) and split it down into `budget_points` per epic.
- Stage 2 (elaboration): deliverables take points from `register` (`base_story_points`) or explicit `points` (requiring `points_override_reason`) and roll up into `planned_points`.
- Sections 1 to 4 (period, resources, quarter budget, epic budgets) and register/approval integrity rules exit `1` on disagreement; sections 5 and 6 (elaboration and person load) report over-subscription without failing.
- A sprint row may carry an optional `budget_share`. The check warns when the named shares add up past the quarter's recorded budget, and is silent when no budget is recorded. The warning does not fail the run.

## Bridging AAW work items in register mode

Bind `workItemsDir` to read `<workItemsDir>/*/progress.yaml` epics matching `planning_period` alongside `work_item.yaml` (`work_item.yaml` wins on duplicate ID with a warning; `--apply` only patches `work_item.yaml`). Never edit `work_item.yaml` by blind text range; parse, modify and serialise cleanly.

## Regenerating workspace derived views

Where `commands.regenerate` and `commands.check` are declared in `skill-bindings.toml`, run them after model edits and align any prose assertions in `quarterDir` to the derived views.
