#!/usr/bin/env python3
"""Configure an existing local Clay session; never accept a secret on the CLI."""
import argparse
import json
import os
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--session-file", type=Path, required=True)
p.add_argument("--workspace", type=int, required=True, action="append")
p.add_argument("--max-run-rows", type=int, default=10)
p.add_argument("--config", type=Path, default=Path.home() / ".config/rex/plugin.json")
a = p.parse_args()
if not a.session_file.is_file() or not a.session_file.is_absolute():
    p.error("Use an existing absolute local session-file path.")
if any(x <= 0 for x in a.workspace) or not 1 <= a.max_run_rows <= 100:
    p.error("Workspace IDs must be positive; max-run-rows must be 1..100.")
if a.config.exists():
    p.error("Configuration already exists. Review and edit it explicitly to avoid replacing another connection.")
a.config.parent.mkdir(parents=True, exist_ok=True)
payload = {"sessionFile": str(a.session_file), "allowedWorkspaceIds": sorted(set(a.workspace)), "maxRunRows": a.max_run_rows}
fd = os.open(a.config, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump(payload, f, indent=2)
    f.write("\n")
print(f"Saved connection settings (no credential copied): {a.config}")
