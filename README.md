# Rex

> **Unofficial. Not affiliated with or supported by Clay. May break without notice.**

Rex lets [Claude Code](https://docs.anthropic.com/en/docs/claude-code), or any other AI coding agent, work inside Clay. It calls Clay's internal API with your own browser session, so you do not need an API key. The agent can build tables, add and run columns, read the results and tell you what the work cost in dollars.

Rex is named after a dog.

**ChatGPT Work / Codex plugin preview:** Rex now exposes its Clay operations as
MCP tools with a table preview. See [PLUGIN.md](PLUGIN.md) for local installation,
verified boundaries and the remaining public-directory release work.

---

**New here? Start with [GETTING_STARTED.md](GETTING_STARTED.md).** It takes you from a fresh clone to your first campaign table on about ten rows, and explains what Rex gives you out of the box and what you bring yourself.

---

## What's new in v2.1

**See what the whole workspace spent.** The new [`workspace-cost-audit`](skills/workspace-cost-audit/SKILL.md) skill runs `clay_workspace_costs.py`, a read-only monthly audit of one Clay workspace:

- **Clay credits** for the month, from Clay's daily credit series, broken down by table, workbook, integration and day.
- **AI provider dollars** (what AI columns billed your own OpenAI, Anthropic or Gemini key) by table, column and model, from the cost Clay stores on each AI cell. Refunded cells are left out.
- **Two separate totals.** Credits and provider dollars land on different bills, so the report never adds them.
- **Gates that fail closed.** A missing or duplicate day, a duplicate id, an incomplete read or a breakdown that explains too little of the total stop the run with an error code, and no report is written.

```bash
python3 clay_workspace_costs.py --workspace <workspace id> --month 2026-09
```

It writes `report.json` and CSVs to `reports/`, which git ignores. It only reads: its HTTP session refuses every method except GET. For one table in detail, keep using `calculate-costs` or ClayLens.

## What's new in v2

**Build a whole outbound workbook.** The new [`build-clay`](skills/build-clay/SKILL.md) skill teaches the agent to build or audit a complete outbound workbook with:

- **A Companies table** that shows which accounts belong in the campaign and why.
- **Two ways of finding people** at those companies: Clay's Find People search, plus a Claygent web-research column for the people the database misses.
- **One shared People table** where both sources land. All enrichment, qualification and copy happen there, once.
- **One-record proof before scale.** Every new column runs on one real record and gets checked before it touches the rest of the table.

**Prompts that work on every row.** The new [`prompt-builder`](skills/prompt-builder/SKILL.md) skill writes the prompts for AI columns. Each prompt runs on thousands of rows, returns JSON that matches a schema, and is tested on the exact model that will run it.

**Cost in dollars and in credits.** See what each column and each row cost, in dollars and in Clay credits, from the same data Clay bills from. Get it in code with `clay.print_cost_report()` ([`calculate-costs`](skills/calculate-costs/SKILL.md)), or live in the browser with the **ClayLens** Chrome extension ([`claylens/`](claylens/README.md)).

**Bulk export.** Export many tables to CSV in one call ([`export-tables`](skills/export-tables/SKILL.md)).

**Safer defaults.** v1 could get expensive or break columns without telling you. v2 fixes that:

- **New tables are created with auto-run off.** With auto-run on, adding a column runs it on every row straight away. On a big table that can use up a month of credits before you notice. You now opt in with `auto_run=True`.
- **`update_column()` no longer wipes AI column settings.** Clay replaces a column's whole config on update, so changing only the prompt used to delete the model, schema and account. Rex now reads the column first and merges your change in.
- **Every API call has a timeout**, so an expired cookie fails fast instead of hanging.
- **New helpers:** `clone_column()` (copy a working AI column and change only the prompt), `create_find_companies_source()` / `create_find_people_source()`, `create_route_row_column()` ("Send table data"), and column groups.
- **Docs fixed.** Find People and Find Companies need different settings. The old docs said they were the same, which gave a 400. The docs also now say that a mistyped model name can leave a column queued forever.

**From a campaign brief to a live table.** Four new skills take a campaign from idea to a table you can show:

- [`campaign-contract`](skills/campaign-contract/SKILL.md) writes the campaign down as one Markdown contract: one section per Clay object in build order, every prompt verbatim, the model, the run conditions and the expected funnel.
- [`design-clay-table-json`](skills/design-clay-table-json/SKILL.md) turns the contract into an importable table JSON. It applies the Clay rules that prevent the usual failures: run conditions on every paid column, the row limit inside the search query, a free preview of the search before you commit, and a demo view that shows every source and AI column next to its answer.
- [`import-clay-table`](skills/import-clay-table/SKILL.md) imports the table with nothing running and pulls a small source. It proves every paid column on one row that should qualify and one that should not. Before it runs the rest, it projects the spend from the real per-cell cost of the proven rows and refuses to start if the projection exceeds your budget. It checks once, before the run, and does not stop a run partway.
- [`save-clay-schema`](skills/save-clay-schema/SKILL.md) exports the table you approved, including your manual edits. It checks that the table re-imports cleanly and adds it to your own `registry/`, so the next build starts from something that worked.

The pipeline reads your workspace, folder, auth accounts, models and budget from `rex-config.json` (copy [`rex-config.example.json`](rex-config.example.json)). It never guesses a workspace and refuses one your Clay session cannot see. Each command writes only inside the workbook of the table you name, in the configured workspace.

Full list of changes: [CHANGELOG.md](CHANGELOG.md).

---

## Requirements

```
Python 3.9+
requests
playwright (for clay_browser.py only)
```

```bash
pip install -r requirements.txt
python -m playwright install chromium  # only if using clay_browser.py
```

---

## Quick Start

**1. Get your session cookie.** Follow [COOKIE_SETUP.md](COOKIE_SETUP.md).

**2. Create `clay-session.json`** in the same directory:
```json
{"claysession": "s%3Ayour-cookie-value-here"}
```

**3. Use the client:**
```python
from clay_client import ClayClient

clay = ClayClient()                      # uses the first workspace your session can see
# clay = ClayClient(workspace_id=12345)  # pass it if you belong to more than one
# [clay] logged in as you@company.com | workspace 12345

# List all tables
tables = clay.list_tables()
for t in tables:
    print(t["name"], t["id"])

# Get records
records = clay.list_records(table_id, view_id)
for r in records:
    print(r["cells"])
```

---

## Using the skills with Claude Code

Symlink each folder in `skills/` into `.claude/skills/` inside the clone and run Claude Code from there (see [GETTING_STARTED.md](GETTING_STARTED.md), section 2). Use a symlink, not a copy: the pipeline scripts find `clay_client.py`, `clay_flow.py` and `rex-config.json` by walking up from their own location, so a copied skill cannot find them. Then ask in plain words, for example "build the Clay workbook for this segment" or "what did this table cost?".

---

## What's in the box

Authentication uses your browser session cookie. You do not need an API key.

| File | What it is |
|------|-----------|
| `clay_client.py` | Python SDK for Clay's internal REST API. Create tables, add columns, run enrichments, export and import schemas, calculate real cost, bulk-export. |
| `clay_costs.py` | Per-cell cost and telemetry extraction and aggregation (provider-cost table, credit lookup). `print_cost_report()` runs on it. |
| `clay_workspace_costs.py` | Read-only monthly cost audit of a whole workspace: Clay credits by table, integration and day, AI provider dollars by table, column and model, with consistency gates. Run it from the command line; see `skills/workspace-cost-audit`. |
| `clay_flow.py` | Workbook-scoped Clay client used by the pipeline scripts: an explicit workspace, a write guard that refuses tables outside the approved workbook, and the source, view and import routes the importer needs. |
| `clay_browser.py` | Playwright daemon that captures `api.clay.com` traffic in real time. Use it to find the input parameter names of undocumented action types. |
| `action-registry.md` | Catalog of known Clay actions with exact keys, package IDs, inputs, outputs and gotchas |
| `clay-api-reference.md` | API reference: endpoints, column schemas, action types |
| `claylens/` | Companion Chrome extension. It runs the same cost math as `clay_costs.py` live in the browser, as a dashboard with charts for a Clay table. See [claylens/README.md](claylens/README.md). |
| `GETTING_STARTED.md` | Setup, configuration and your first campaign build |
| `skills/` | SKILL.md files that teach an AI agent how to use Rex: `build-clay`, `prompt-builder`, `campaign-contract`, `design-clay-table-json`, `import-clay-table`, `save-clay-schema`, `calculate-costs`, `workspace-cost-audit`, `export-tables` |
| `tests/` | Offline tests for the client's safety defaults, the schema exporter and the workspace cost audit (no Clay account needed) |
| `rex-config.example.json` | Template for `rex-config.json`: workspace, folder, auth accounts, models and budget for the pipeline scripts. |
| `registry/` | Your approved table schemas, saved by `save-clay-schema` and read by `design-clay-table-json`. Starts empty. |
| `COOKIE_SETUP.md` | Step-by-step guide to extract your session cookie from Chrome |
| `clay-session.json.example` | Template for the session file |
| `requirements.txt` | Python dependencies |

---

## clay_client.py: the SDK

### Table management
```python
table = clay.create_table("My New Table")          # auto-run OFF by default
table_id, workbook_id = table["id"], table["workbookId"]
clay.list_tables()
```

### Column creation
```python
# Text column
clay.create_column(table_id, {"type": "text", "name": "Company Name"})

# AI column, safest way: copy a working AI column and change only the prompt
clay.clone_column("t_known_good", "f_known_good_ai", table_id, "Qualify Company",
                  input_overrides={"prompt": '"Company: " + {{f_name_field_id}}'})

# AI column from scratch (Create Content / Use AI)
clay.create_action_column(table_id, "Qualify Company",
    action_key="use-ai",
    package_id="67ba01e9-1898-4e7d-afe7-7ebe24819a57",
    inputs={
        "useCase": '"use-ai"',
        "model":   '"gemini-2.5-flash"',   # use a model id that exists in YOUR workspace
        "prompt":  '"Company: " + {{f_name_field_id}}',
    },
    auth_account_id="YOUR_AUTH_ACCOUNT_ID")

# Change only the prompt; model, schema and account are kept
clay.update_column(table_id, col_id, {"typeSettings": {
    "inputsBinding": [{"name": "prompt", "formulaText": '"New prompt"'}]}})
```

### Run enrichments and wait
```python
clay.run_column(table_id, [col_id], record_ids=[...])
records = clay.run_and_wait(table_id, [col_id], record_ids=[one_record_id], timeout=120)
```

### Schema export/import
```python
# Export (field IDs → portable column name references)
schema = clay.export_schema(table_id)

# Import into another table (resolves dependencies automatically)
new_table = clay.create_table("Cloned Table")
clay.import_schema(new_table["id"], schema)
```

### Other operations
- `clay.create_records(table_id, [{"col_id": "value"}, ...])`: add records
- `clay.update_record(table_id, record_id, {"col_id": "value"})`: update a record
- `clay.delete_records(table_id, [record_ids])`: delete records
- `clay.set_condition(table_id, col_id, condition)`: add "Only run if" logic
- `clay.generate_formula(table_id, "natural language description")`: AI formula generation
- `clay.search_enrichments("keyword")`: discover available actions
- `clay.list_auth_accounts()`: list connected integrations
- `clay.get_column(table_id, col_id)`: read one column's full live config
- `clay.create_find_companies_source(...)` / `clay.create_find_people_source(...)`: Find Companies / Find People source tables
- `clay.create_route_row_column(...)`: "Send table data" into another table
- `clay.create_field_group(...)` / `clay.get_field_groups(...)`: column groups

### Cost calculation

Rex reads per-cell dollar spend and Clay credit usage from the same fields Clay's own billing uses, so the report shows what was actually spent. See [skills/calculate-costs](skills/calculate-costs/SKILL.md).

```python
summary = clay.print_cost_report(table_id)
# prints: total spend, credits, cost by column, top-10 most expensive rows
# summary["totals"]["total_cost_usd"], summary["by_column"], summary["top_rows"]
```

For the live, in-browser version of the same cost math, see [claylens/](claylens/README.md).

For a whole workspace over a month, use the command-line audit instead. See [skills/workspace-cost-audit](skills/workspace-cost-audit/SKILL.md).

```bash
python3 clay_workspace_costs.py --workspace <workspace id>              # current UTC month
python3 clay_workspace_costs.py --workspace <workspace id> --month 2026-08
```

### Bulk export

Export multiple tables to CSV and download them to disk in one call. See
[skills/export-tables](skills/export-tables/SKILL.md).

```python
results = clay.export_tables(["t_abc123", "t_def456"], out_dir="./exports")
# {table_id: "ok (N bytes) -> path"} or {table_id: "error: ..."} per table
```

---

## clay_browser.py: API discovery

A Playwright daemon that runs in the background, captures all `api.clay.com` requests and responses, and lets you query them. Use it when you need the input parameter names for an action type that is not in the registry yet.

### Usage

```bash
# Start the daemon
python clay_browser.py launch --headless

# Navigate to a Clay table
python clay_browser.py goto "https://app.clay.com/workbooks/..."

# Interact with the UI
python clay_browser.py click "Add enrichment" --role button
python clay_browser.py fill "LeadMagic" --placeholder "Search"
python clay_browser.py click "Find Work Email"

# See what API calls were made
python clay_browser.py requests --filter fields --last 5

# Other commands
python clay_browser.py snapshot          # accessibility tree of current page
python clay_browser.py screenshot out.png
python clay_browser.py eval "document.title"

# Stop the daemon
python clay_browser.py close
```

### How it works

- Forks a daemon process that listens on a UNIX socket (`/tmp/clay-browser/server.sock`).
- Injects your session cookie from `clay-session.json`.
- Attaches Playwright request and response listeners to capture all `api.clay.com` traffic.
- Writes captured requests as JSONL to `/tmp/clay-browser/requests.jsonl`.

### Commands

| Command | Description |
|---------|-------------|
| `launch [--headless]` | Start the browser daemon |
| `close` | Shut down the daemon |
| `goto <url>` | Navigate to a URL |
| `snapshot` | Accessibility tree snapshot of the page |
| `screenshot [path]` | Save a PNG screenshot |
| `click <text> [--role] [--nth]` | Click an element by text |
| `fill <text> [--placeholder]` | Type text into an input |
| `requests [--filter] [--last N]` | Show captured API calls |
| `eval <js>` | Execute JavaScript in page context |
| `click_selector <selector>` | Click by CSS selector |

---

## action-registry.md: action catalog

A reference of all known Clay actions with exact specifications. Each entry includes:

- **`key`:** the `actionKey` identifier
- **`package`:** the `actionPackageId` UUID
- **`inputs`:** exact field names, types, required or optional
- **`output`:** keys you can read with `?.field_name` formulas
- **`auth`:** which auth account type to use
- **`gotchas`:** common mistakes

Categories covered: AI & Content, Enrichment (MixRank), Sources (Find People/Companies), Lookups, HTTP API, Integrations (Instantly, HeyReach, Google Sheets), Social (LinkedIn Posts).

When you meet an action that is not in the registry, use `clay_browser.py` to discover its inputs.

---

## Authentication

Clay authenticates with a `__Host-claysession` cookie (two leading underscores) that is set when you log in through the browser. The Python client reads its value from the existing `claysession` key in `clay-session.json` and sends it as `__Host-claysession` over HTTPS to `api.clay.com`.

See [COOKIE_SETUP.md](COOKIE_SETUP.md) for how to extract the cookie from Chrome DevTools.

---

## Gotchas

These took hours to figure out. `clay-api-reference.md` has the full list.

- **`GET /views/{id}/records` returns its rows under `"results"`.** There is no `"records"` key.
- **Pagination is broken.** The API always returns the same first N records, whatever the offset or cursor. Use the 2-step `ids → bulk-fetch` approach in `clay_client.py`.
- **`queryString` and `headers` in HTTP API columns must use `formulaMap`.** `formulaText` splits JSON character by character.
- **Formula columns must be created as text first**, then PATCHed with `formulaText` + `formulaType: "text"`.
- **`answerSchemaType` requires `formulaMap`.** With `formulaText` it fails without an error. `jsonSchema` must be double JSON-encoded. `_metadata` with `modelSource: '"user"'` (inner quotes) is required.
- **`dataTypeSettings`:** `{"type": "text"}` renders best in the Clay UI, but some workspaces return 400 for `text` when `answerSchemaType` is set. Cloning a working column avoids guessing.
- **A mistyped or unknown model name can leave a column queued forever**, with no error. Copy the model id from a working column and run one record first.
- **Partial `typeSettings` updates wipe the rest** when sent raw. `update_column()` merges for you; raw `clay.patch()` does not.
- **Find People and Find Companies are configured differently** (`hasEvaluatedInputs`, LinkedIn URL field name). Use the client helpers.
- **`actionKey` must be `"use-ai"`.** Using `"ai"` drops all `inputsBinding` without an error.
- **Prompt escaping:** no `{single_braces}` in prompt text (Clay parses them as field refs). No unescaped `"quotes"` inside formula strings (they empty the prompt without an error). Use `Clay.formatForAIPrompt({{field}})` for field injection.
- **Formula `.indexOf()` and `.includes()` are unreliable.** Use `/pattern/i.test(String({{f_id}}) || "")` instead.
- **Lookup columns use the `fields|` prefix** for filter inputs: `fields|targetColumn`, `fields|filterOperator`, `fields|rowValue`.
- **Webhook source tables need formula extractors.** Data columns are NOT populated automatically; PATCH them with `formulaText` + `formulaType`.

---

## Disclaimer

This repo documents behavior observed in browser network requests (HAR files). It is not affiliated with Clay and may break if Clay changes its internal API. Use at your own risk.

---

## License

[MIT](LICENSE)
