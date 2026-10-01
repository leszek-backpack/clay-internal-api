#!/usr/bin/env python3
"""Explicit live MCP canary. Creates one labelled demo workbook; no paid actions."""
import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


async def main(workspace: int, existing_table: str | None):
    p = StdioServerParameters(command=sys.executable, args=[str(ROOT / "rex_mcp.py")])
    receipt = {"at": datetime.now(timezone.utc).isoformat(), "workspace": workspace,
               "transport": "MCP stdio", "paid_actions": False, "chatgpt_conversation_tested": False}
    path = ROOT / "runs/plugin-canary.json"
    path.parent.mkdir(exist_ok=True)
    def save():
        path.write_text(json.dumps(receipt, indent=2) + "\n")
    async with stdio_client(p) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            receipt["tools"] = [t.name for t in (await session.list_tools()).tools]
            async def call(tool_name, **args):
                res = await session.call_tool(tool_name, args)
                if res.isError:
                    raise RuntimeError(f"{tool_name}: {res.content}")
                return res.structuredContent or json.loads(res.content[0].text)
            await call("rex_connection")
            if existing_table:
                await call("rex_pause_table", workspace_id=workspace, table_id=existing_table)
                t = await call("rex_read_table", workspace_id=workspace, table_id=existing_table)
            else:
                t = await call("rex_create_table", workspace_id=workspace, name="Rex plugin demo · 2026-10-01")
            receipt["table"] = t["id"]; receipt["url"] = t["url"]; save()
            base = {"workspace_id": workspace, "table_id": t["id"]}
            name = await call("rex_add_column", **base, definition={"name": "Demo company", "type": "text"})
            size = await call("rex_add_column", **base, definition={"name": "Employees", "type": "text"})
            decision = await call("rex_add_formula", **base, name="Demo qualification",
                                  formula='Number({{' + size['id'] + '}}) >= 50 ? "Qualified" : "Not a fit"')
            r = await call("rex_add_rows", **base, rows=[{name["id"]: f"Fictional demo {i+1}", size["id"]: str(n)}
                                                        for i, n in enumerate([10, 50, 200])])
            ids = [x["id"] for x in r["rows"]]
            if len(ids) != 3:
                raise RuntimeError("Clay did not acknowledge three rows")
            await call("rex_run_columns", **base, column_ids=[decision["id"]], record_ids=[ids[0]])
            for _ in range(10):
                readback = await call("rex_read_rows", **base)
                cells = {r["id"]: r.get("cells", {}).get(decision["id"], {}) for r in readback["rows"]}
                if cells.get(ids[0], {}).get("value") == "Not a fit":
                    break
                await asyncio.sleep(2)
            else:
                raise RuntimeError("First-row formula proof did not complete")
            await call("rex_run_columns", **base, column_ids=[decision["id"]], record_ids=ids[1:])
            expected = dict(zip(ids, ["Not a fit", "Qualified", "Qualified"]))
            for _ in range(10):
                readback = await call("rex_read_rows", **base)
                actual = {r["id"]: r.get("cells", {}).get(decision["id"], {}).get("value")
                          for r in readback["rows"] if r["id"] in expected}
                if actual == expected:
                    break
                await asyncio.sleep(2)
            else:
                raise RuntimeError(f"Formula results mismatch: {actual}")
            receipt.update(status="MCP_CANARY_PASSED", rows=3, totalRows=readback["totalRows"],
                           created_this_run=existing_table is None, values=list(actual.values()))
            save()
            print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=int, required=True)
    parser.add_argument("--table", help="Resume an empty, explicitly identified demo table after a failed creation proof.")
    args = parser.parse_args()
    asyncio.run(main(args.workspace, args.table))
