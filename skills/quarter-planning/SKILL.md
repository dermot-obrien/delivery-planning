---
name: quarter-planning
description: "Fluid quarterly capacity planning on top of AI-Assisted Work: gather deliverables across epics, sanity-check committed and proposed scope against team capacity, and help balance commitments before locking them in. Also supports optional strict register mode (calendar, resourcing, framing, epic cards, links and WSJF requests). Use when planning a quarter, sizing deliverables, checking capacity vs scope, or closing a quarter."
license: CC-BY-4.0 AND Apache-2.0. Content under CC BY 4.0, code under Apache-2.0; see LICENSE and NOTICE.
compatibility: "Python 3.11+ and PyYAML. Works directly with AAW work items (.aaw-config.yaml / change/work-items/) and optional capacity.yaml; also supports [suite.quarter-planning] in .agents/skill-bindings.toml for full register mode."
metadata:
  author: dermot-obrien
  version: "3.8.2"
  homepage: "https://github.com/dermot-obrien/delivery-planning"
  x-skill-requires: ""
  x-derived-from: "https://github.com/dermot-obrien/ai-assisted-work/tree/78ec34e732ace27cc50d322d33383a75fa628092/skills/quarter-planning"
---

# Quarter Planning

Fluid, supportive capacity planning built on top of `work` (`WI-*/progress.yaml`). Gather deliverables across epics, sanity-check them against realistic team capacity, and help the user decide what to commit versus defer. Never decide scope cuts yourself: surface the numbers and options clearly and let the user choose.

## Modes (start light, add rigour only when wanted)

| Workspace setup | Mode | Command | Read |
|---|---|---|---|
| AAW workspace (`.aaw-config.yaml` or `change/work-items/`), optional `capacity.yaml` | Fluid AAW sanity check (default) | `python <skill>/bin/quarter.py --sanity [--quarter Q2-FY27]` | [references/sanity-check.md](references/sanity-check.md) |
| Full `.agents/skill-bindings.toml` with `[suite.quarter-planning]` | Formal register mode (top-down budgets, cards, links, WSJF) | `python <skill>/bin/quarter.py --quarter <slug>` | [references/register-mode.md](references/register-mode.md) |

Load secondary references only when needed:
- Framing against a definition ladder, approval stages or quarter close: [references/framing-and-approvals.md](references/framing-and-approvals.md)
- Exact file/column contracts (`capacity.yaml`, `progress.yaml`, optional registers): [references/data-contract.md](references/data-contract.md)
- Upgrading older planning files (`schema_version < 2` or legacy 3-CSV / `work_item.yaml` layouts): [references/migrate.md](references/migrate.md)

## Standing rules

1. Evergreen check: before editing planning files, check `schema_version` in `capacity.yaml` (or whether legacy 3-CSV / `work_item.yaml` files exist). If behind `schema_version: 2` (or migrating from legacy registers), read [references/migrate.md](references/migrate.md) first. Never mutate during read-only checks.
2. Derive, do not duplicate: let `bin/quarter.py` compute all capacity totals and deliverable rollups from the inputs; never ask the user to hand-maintain redundant summary totals.
3. Advisory by default: over-subscription, unsized deliverables and partial approvals are scoping conversations, not errors. Use `--strict` only when CI or the user explicitly wants a hard gate.
4. Keep commitment distinct from build state: `approval` (`draft | sized | validated | approved`) tracks commitment; `state` (`planned | drafted | in_review | accepted`) tracks delivery. Only mark `approval: approved` on the user's say-so.
5. Account for ongoing and ad hoc work: keep an `ad_hoc_reserve_pct` buffer in `capacity.yaml` (or list ongoing/ad hoc work items alongside committed epics) so unplanned work does not silently break quarterly commitments.
6. Verify workspace setup anytime with `python <skill>/bin/check.py` from the workspace root.

## Common flows

- Sanity-check a quarter: run `quarter.py --sanity --quarter <label>` -> review net capacity vs committed and proposed deliverables, unsized items and per-owner load -> help the user move lower-priority deliverables to `draft` or the next quarter until committed fits capacity.
- Size deliverables: set inline `points` on each deliverable in `progress.yaml`, or inherit `base_story_points` from optional `deliverables_register`. No override reason is required unless the workspace uses strict register mode.
- Commit deliverables: once capacity fits and the user confirms, set `approval: approved` on the chosen deliverables in `progress.yaml`.
- Formal register mode (`--budget`, `--apply`, `--cards`, `--links`, `--backlog`): read [references/register-mode.md](references/register-mode.md). A sprint row may carry an optional `budget_share`. The check warns when the named shares add up past the quarter's recorded budget, and is silent when no budget is recorded.
