# ClayLens

A Chrome extension that adds a cost-analytics dashboard to `app.clay.com` tables — using your live Clay session, zero auth setup. Rex's companion browser extension: same cost math as `clay_client.py`'s `get_cell_costs()` / `print_cost_report()`, but live in the browser with charts instead of a terminal report.

> **Unaffiliated with Clay. Load Unpacked only — not on the Chrome Web Store.**

## What it does

Click the toolbar icon while viewing a Clay table → opens an analytics overlay with:

- 4 KPI cards: total spend, credits used, rows analyzed, cost per success (with refunded + uncosted callouts)
- Doughnut: cost share by column (top-8 + Other)
- Bar: cost distribution across columns
- Sortable, filterable columns table: name, model, runs, success%, errors, cost, $/run, p50, p95, share
- Top-50 most expensive rows with cell-level drill-down on click
- CSV export of the columns table

This is the analytics dashboard only — earlier schema-clone/template/verify modules from the internal tool this was ported from are not included here; they weren't wired into the UI and depended on OR-specific pipeline conventions that don't belong in a public repo.

## Install (Load Unpacked)

1. Open `chrome://extensions`.
2. Enable **Developer mode** (top right).
3. Click **Load unpacked** → pick this folder (`rex/claylens/`).
4. Pin the extension to your toolbar (puzzle icon → pin).
5. Open any Clay table (`https://app.clay.com/workspaces/.../tables/t_xxx`).
6. Click the ClayLens icon → the analytics dashboard opens.

After install, refresh any already-open Clay tabs once so the content script attaches (Chrome doesn't retro-inject content scripts).

## How costs are computed

ClayLens reads actual cost data from each cell's payload — it doesn't estimate.

- **LLM cost (`total_cost_usd`)**: from `cell.externalContent.fullValue.totalCostToAIProvider` (Claygent uses `costDetails.totalCostToAIProvider`).
- **Clay credits**: prefers `cell.externalContent.upfrontCreditUsage.totalCost` (ground truth from Clay) over the lookup table in `lib/provider-costs.js`. Find People / Find Companies are explicitly 0 credits.
- **Effective $ per cell** = LLM cost + (credits × $0.014).
- **Refunded cells** are subtracted from `net_cost_usd` and shown separately in the totals card.
- **Uncosted cells** (ran but no cost data and no known actionKey) are flagged in the totals card — never silently zeroed.

Some entries in `lib/provider-costs.js` are marked `source: "guess"` — verify per-action $ in Clay's UI before relying on those numbers for anything client-facing.

## Architecture

```
manifest.json         MV3
content.js             Detects table context (workspaceId/tableId/viewId) from URL
background.js          Service worker — message router + bulk-fetch driver + IndexedDB cache
analytics.html/js       Dashboard UI
styles.css              Dark theme matching Clay
vendor/chart.umd.min.js Chart.js v4.4.0

lib/
├── clay-api.js           Single source of truth for api.clay.com/v3 traffic
├── cost-extractor.js     Per-cell cost field extraction (same semantics as ../../clay_costs.py)
├── model-prices.js       LLM model price catalog
├── provider-costs.js     Clay actionKey → credit cost
├── column-classifier.js  Heuristic classifier for AI columns (copy/research/classification)
└── aggregator.js         Pure aggregation: totals, byColumn, byRow, top-50
```

## Data flow

```
analytics.js  ──{action: 'analyze'}──►  background.js
                                            │
                                            ├─ getTable(tableId)               → field configs
                                            ├─ getRecordIds(tableId, viewId)   → record IDs
                                            ├─ fetchRecordsParallel (per-record GET, 20 workers)
                                            │      │
                                            │      └─ for each cell: extractCostFields()
                                            │
                                            ├─ aggregate(allCells, columnMeta) → totals + byColumn + byRow
                                            ├─ cacheExtraction (IndexedDB, keyed by workspaceId:tableId, 1h TTL)
                                            │
                                            └─ broadcast 'analyzeProgress' after each batch
                                            └─ respond {ok: true, extraction}  (byRow stripped from the wire payload — stays in IndexedDB)
                                                          │
                                                          ▼
                                                   analytics.js renders
```

## Performance

- Analyze on a 200-row table: ~2s.
- Analyze on a 5,000-row table: ~15s (5 AI columns, 20-worker per-record fetch).
- IndexedDB cache: hit reload returns instantly. Stale-mark after 30min, hard-expire after 1h.
- A `chrome.alarms` heartbeat keeps the service worker alive during long analyzes on very large tables (MV3 workers otherwise terminate after ~30s idle, which would silently drop a big run).
- Repeated clicks / tab-refocus while an analyze is already running join the in-flight run instead of starting a duplicate parallel fetch.

## Troubleshooting

**"Open a Clay table to begin"** → the extension only activates on `https://app.clay.com/*` URLs with a `tables/t_xxx` segment.

**"Session expired"** → your Clay session cookie is gone. Refresh `app.clay.com` and try again. ClayLens piggybacks on your logged-in session — there is no separate auth.

**Costs look wrong** → check the `uncosted_cells` count in the totals card. If high, those are cells (often action columns) whose `actionKey` isn't in `lib/provider-costs.js`. Add the entry there with `source: "guess"` after verifying in Clay's UI.

**429 rate-limit errors** → background uses exponential backoff (250ms / 500ms / 1s, 3 retries). If you're still hitting limits on a huge table, lower `FETCH_WORKERS` in `background.js` (default 20).

## Known limitations

- Estimating costs for un-run cells (token-prediction) is out of scope — this only reports actual spend.
- Some Clay credit costs in `lib/provider-costs.js` are best-guess (marked `source: "guess"`) — verify per-call $ in Clay UI before relying on them for client-facing numbers.
- `pickViewId` matches "All rows" by exact string; if your view has a different name it falls back to the first view, which may cap at fewer records than the full table.
- No cross-table portfolio dashboard, no time-series cost chart, no cheaper-model recommendation engine.

## License

[MIT](../LICENSE) — same as the rest of Rex.
