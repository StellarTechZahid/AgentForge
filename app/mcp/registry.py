from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PYTHON = sys.executable

# Each server is an independent MCP process communicating over STDIO.
SERVERS = {
    "web_intelligence": {
        "name": "Web Intelligence",
        "description": "Search the public web and extract readable page content.",
        "command": PYTHON,
        "args": [str(ROOT / "mcp_servers" / "web_intelligence" / "server.py")],
        "cwd": str(ROOT),
    },
    "knowledge_base": {
        "name": "Knowledge Base",
        "description": "Save and search research notes in the local knowledge store.",
        "command": PYTHON,
        "args": [str(ROOT / "mcp_servers" / "knowledge_base" / "server.py")],
        "cwd": str(ROOT),
    },
    "analytics": {
        "name": "Analytics",
        "description": "Read AgentForge execution statistics and history.",
        "command": PYTHON,
        "args": [str(ROOT / "mcp_servers" / "analytics" / "server.py")],
        "cwd": str(ROOT),
    },
}


def enabled_servers() -> dict:
    raw = os.getenv("AGENTFORGE_ENABLED_SERVERS", "all").strip()
    if raw == "all":
        return SERVERS
    names = {item.strip() for item in raw.split(",") if item.strip()}
    return {key: value for key, value in SERVERS.items() if key in names}
