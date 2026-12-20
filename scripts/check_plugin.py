#!/usr/bin/env python3
"""Check the plugin files without Claude Code installed: valid JSON, the required fields, the vendored skill.

Standard library only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main() -> int:
    problems: list[str] = []
    plugin = load("plugin/.claude-plugin/plugin.json")
    for field in ("name", "version", "description", "author", "homepage", "repository", "license", "keywords"):
        if field not in plugin:
            problems.append(f"plugin.json: {field} is missing")
    if plugin.get("name") != "faxforagents-plugin":
        problems.append("plugin.json: name must be faxforagents-plugin")
    market = load(".claude-plugin/marketplace.json")
    for field in ("name", "owner", "plugins"):
        if field not in market:
            problems.append(f"marketplace.json: {field} is missing")
    entries = market.get("plugins", [])
    if len(entries) != 1 or entries[0].get("source") != "./plugin" or entries[0].get("name") != plugin.get("name"):
        problems.append("marketplace.json: one entry named like the plugin with source ./plugin")
    mcp = load("plugin/.mcp.json")
    server = mcp.get("mcpServers", {}).get("faxforagents", {})
    if server.get("url") != "https://mcp.faxforagents.com/mcp/":
        problems.append(".mcp.json: the hosted server url must be https://mcp.faxforagents.com/mcp/")
    if "${user_config.FAXFORAGENTS_API_KEY}" not in json.dumps(server):
        problems.append(".mcp.json: the key must come from ${user_config.FAXFORAGENTS_API_KEY}")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```json\n(.*?)```", readme, re.S)
    stdio = [json.loads(b)["mcpServers"]["faxforagents"] for b in blocks if '"command": "npx"' in b]
    if len(stdio) != 1 or stdio[0].get("args") != ["-y", "faxforagents-mcp@0.6.0"]:
        problems.append("README.md: one stdio example with args -y faxforagents-mcp@0.6.0")
    # The directory takes only these file types from an organization that isn't Verified,
    # and refuses any second file Claude Code can load as settings, a command or an agent.
    allowed = {".md", ".txt", ".json", ".yaml", ".yml", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico"}
    for path in sorted((ROOT / "plugin").rglob("*")):
        rel = path.relative_to(ROOT / "plugin").as_posix()
        if path.is_dir():
            continue
        if path.suffix.lower() not in allowed and path.name != "LICENSE":
            problems.append(f"plugin/{rel}: the directory refuses this file type")
        if rel.endswith(".mcp.json") and rel != ".mcp.json":
            problems.append(f"plugin/{rel}: a second MCP config is refused by the directory, show it in README.md")
    skill = ROOT / "plugin" / "skills" / "fax-for-agents" / "SKILL.md"
    if not skill.is_file() or not skill.read_text(encoding="utf-8").startswith("---\nname: fax-for-agents\n"):
        problems.append("plugin/skills/fax-for-agents/SKILL.md is missing or its frontmatter does not start with the name")
    for problem in problems:
        print(f"check_plugin: FAIL: {problem}", file=sys.stderr)
    if not problems:
        print("check_plugin: OK")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
