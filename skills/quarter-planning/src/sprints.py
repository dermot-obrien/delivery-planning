# SPDX-FileCopyrightText: 2026 Dermot O'Brien
# SPDX-License-Identifier: Apache-2.0
"""A sprint's share of the quarter budget.

A sprint planning period may carry budget_share, an optional number. The check
warns when the named shares of a quarter add up past the quarter's budget.
When no budget is recorded, the check is silent. A sprint that names no share
is left out of the sum.
"""


def _share(raw):
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def sprint_share_warning(rows, budget):
    """A warning when named sprint shares pass the quarter budget, else None.

    budget is the quarter's recorded budget, or None when none is recorded.
    A row is a sprint when its type is sprint. Shares are the budget_share
    values that are numbers.
    """
    if budget is None:
        return None
    named = []
    for row in rows or []:
        if not row:
            continue
        if str(row.get('type') or '').strip().lower() != 'sprint':
            continue
        share = _share(row.get('budget_share'))
        if share is None:
            continue
        period = str(row.get('period_id') or 'sprint').strip() or 'sprint'
        named.append((period, share))
    if not named:
        return None
    total = sum(share for _, share in named)
    if total <= float(budget) + 1e-9:
        return None
    detail = ', '.join('%s %.1f' % (period, share) for period, share in named)
    return ('the named sprint shares total %.1f, past the quarter budget of %.1f (%s)'
            % (total, float(budget), detail))
