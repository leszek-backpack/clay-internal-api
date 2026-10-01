#!/usr/bin/env python3
"""Package Rex from an explicit allowlist. Never copy sessions, runs or .env files."""
import argparse
import json
import shutil
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
FILES = [".codex-plugin/plugin.json", "rex_mcp.py", "clay_client.py", "clay_flow.py", "clay_costs.py",
         "clay_workspace_costs.py", "requirements-plugin.txt", "action-registry.md", "clay-api-reference.md", "LICENSE", "PLUGIN.md", "COOKIE_SETUP.md", "docs/plugin-release.md"]
TREES = ["skills", "assets"]


def package(destination: Path, remote_url: str | None = None):
    destination = destination.expanduser().resolve()
    if destination == ROOT or ROOT in destination.parents:
        raise ValueError("Use a destination outside the source checkout.")
    destination.mkdir(parents=True, exist_ok=True)
    paths = [ROOT / p for p in FILES]
    for tree in TREES:
        paths.extend(p for p in (ROOT / tree).rglob("*") if p.is_file() and p.suffix in {".md", ".py", ".json", ".html", ".png", ".svg"}
                     and "__pycache__" not in p.parts)
    def relative_path(source):
        rel = source.relative_to(ROOT)
        # Expose one MCP-first entrypoint. Keep the original methods as reference
        # material rather than nine competing Python-first plugin entrypoints.
        if rel.parts[0] == "skills" and rel.parts[1] != "rex":
            return Path("methods", *rel.parts[1:])
        return rel
    for source in paths:
        if source.is_symlink() or not source.resolve().is_relative_to(ROOT):
            raise ValueError(f"Refusing source outside package: {source.name}")
        target = destination / relative_path(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    if remote_url:
        u = urlsplit(remote_url)
        if u.scheme != "https" or not u.hostname or u.username or u.password or u.query or u.fragment:
            raise ValueError("Use a stable HTTPS MCP URL without credentials, query or fragment.")
        server = {"url": remote_url}
    else:
        uv = shutil.which("uv")
        if not uv:
            raise ValueError("Install uv from its official distribution before packaging a local plugin.")
        server = {"command": uv, "args": ["run", "--no-project", "--python", "3.12",
                  "--with-requirements", str(destination / "requirements-plugin.txt"), str(destination / "rex_mcp.py")]}
    (destination / ".mcp.json").write_text(json.dumps({"mcpServers": {"rex": server}}, indent=2) + "\n")
    archive = destination.parent / ("rex-remote-draft.zip" if remote_url else "rex-local-preview.zip")
    # Archive only files from this build, never arbitrary destination contents.
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for source in paths:
            rel = relative_path(source)
            z.write(destination / rel, rel)
        z.write(destination / ".mcp.json", ".mcp.json")
    print(json.dumps({"plugin": str(destination), "zip": str(archive), "mode": "remote draft" if remote_url else "local preview",
                      "public_submission_ready": False}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--remote-url", help="Only use after deploying a real authenticated multi-user MCP server.")
    args = parser.parse_args()
    package(args.destination, args.remote_url)
