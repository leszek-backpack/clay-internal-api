---
name: calculate-costs
description: "Calculate real $ spend and Clay-credit usage for a Clay table's AI/action columns, from live cell data (not estimates). Use when someone asks what a Clay table cost, which columns are most expensive, which rows are outliers, or whether a batch run is affordable before scaling it up."
---

# Calculate Costs

Rex can read the actual per-cell cost data Clay stores on every action-column
cell — the real dollar spend charged to the AI provider, plus any Clay
credits consumed — and turn it into a report. This is not an estimate: it
reads `cell.externalContent.fullValue.totalCostToAIProvider` and
`cell.externalContent.upfrontCreditUsage`, the same fields Clay's own billing
is built from.

## When to use this

- Someone asks "how much did this table cost to run" or "what's this campaign
  spending on AI."
- Before scaling a batch run from N rows to all rows — check the per-row cost
  on the sample first.
- A table feels expensive and you need to find which column is responsible.
- You need to flag rows that ran but produced no usable cost data
  (`uncosted` cells) before reporting a total — an uncosted cell is not a $0
  cell, it means the data is missing.

## How to run it

```python
from clay_client import ClayClient

clay = ClayClient()
summary = clay.print_cost_report(table_id)
```

This prints a terminal report (total spend, credits, cost by column, top-N
most expensive rows) and returns the same data as a dict:

```python
summary["totals"]["total_cost_usd"]       # gross $ spend across all cells
summary["totals"]["net_cost_usd"]         # after subtracting refunded cells
summary["totals"]["uncosted_cells"]       # ran, but no cost data AND no known
                                           # actionKey price — investigate before
                                           # trusting the total
summary["by_column"]                      # list, sorted by spend descending
summary["top_rows"]                       # 50 most expensive rows, with
                                           # per-cell breakdown
```

For lower-level control — a specific view, a subset of action columns, or the
raw per-cell data before aggregation — use `get_cell_costs(table_id, view_id,
field_ids)` directly and pass the result to `clay_costs.aggregate()` yourself.
Both live in `clay_client.py` / `clay_costs.py`.

## Reading the output

- **`total_cost_usd` vs `total_credits`**: these are two different currencies.
  Claygent/Use AI spend is USD charged to the AI provider. Clay credits are a
  separate unit non-AI enrichment providers consume. Never add them together
  — the report already converts credits to USD at `clay_costs.CLAY_CREDIT_USD`
  ($0.014/credit) for the blended totals, but keep the raw credit count around
  too if someone needs it in Clay's own units.
- **`share_pct` per column**: cost share of a column, out of total gross
  spend. Useful for "which column should I optimize first."
- **`p50_cost` / `p95_cost`**: cost percentiles across successful cells for
  that column — a wide gap between p50 and p95 means a few outlier rows are
  driving the average up, worth inspecting individually via `top_rows`.

## Caveats — do not skip these

- Some entries in `clay_costs.PROVIDER_COSTS` are marked `source: "guess"` —
  they're not screenshot-verified against Clay's UI. Before quoting a
  per-provider $/hit number to a client, check the entry's `source` field via
  `clay_costs.entry_for_action_key(action_key)`. If it says `"guess"`, verify
  in Clay's UI first.
- `uncosted_cells > 0` means real spend is being undercounted, not that those
  cells were free. Investigate before reporting a total as final — usually it
  means an `actionKey` isn't in `PROVIDER_COSTS` yet (add it) or the cell
  genuinely has no cost data from Clay.
- This only reports cost for cells that have already run. It does not
  estimate cost for un-run cells or predict a batch's price before running it.
