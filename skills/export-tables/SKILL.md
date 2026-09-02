---
name: export-tables
description: "Export one or more Clay tables to local CSV files. Use when someone wants a Clay table's data on disk — backup, hand-off, offline analysis — for one table or a short list of tables they already know the IDs of."
---

# Export Tables

Rex can export Clay tables to CSV and download them to a local directory.
This is a thin loop over the existing single-table export — it does not
auto-discover "every table in a workspace." Pass the exact table IDs you
want exported.

## When to use this

- Someone hands you 2-10 specific table IDs and wants CSVs of all of them in
  one call instead of one at a time.
- You need an actual file on disk, not just a signed download URL — the
  underlying Clay export API only returns a URL, this method downloads it.

## When NOT to use this

- "Export every table in my workspace" — there's no auto-discovery here. Call
  `clay.list_tables()` yourself first, filter to the ones you actually want,
  then pass that list. Don't blindly export an entire workspace without
  confirming which tables actually matter — most workspaces have staging and
  scratch tables mixed in with production ones.
- You need the full enrichment JSON from action columns, not just the CSV.
  Native CSV export renders action columns as the literal string
  `"Response"` — use `fetch_all_records_full()` for one table's raw JSON
  instead.

## How to run it

```python
from clay_client import ClayClient

clay = ClayClient()
results = clay.export_tables(
    ["t_abc123", "t_def456"],
    out_dir="./exports",
)
```

Each table gets `{out_dir}/{table_name}.csv` on disk (falls back to the raw
table ID as the filename if the name can't be read or isn't
filesystem-safe). `results` is `{table_id: "ok (N bytes) -> path"}` on
success or `{table_id: "error: ..."}` on failure — one failing table does not
abort the rest of the batch, so always check every value in `results` rather
than assuming success because the call returned.

To export a filtered view instead of the whole table for a specific table,
pass `view_ids={table_id: view_id}`.

## Caveats

- This has no track record yet inside Rex itself — it's a straightforward
  loop over `export_csv()` plus a download step, not a heavily used feature.
  Treat it as functional but unproven at scale; watch the `results` dict for
  partial failures on large batches.
- Exporting many large tables sequentially can take a while — `export_csv()`
  polls Clay's async export job per table before this method downloads it.
