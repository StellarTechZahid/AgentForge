from __future__ import annotations

import asyncio
import json
import os
import time
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.mcp.registry import enabled_servers, ROOT
from app.storage.database import log_execution


class MCPToolError(RuntimeError):
    pass


def _json_schema(schema: dict[str, Any]) -> dict[str, Any]:
    # Groq expects JSON Schema; MCP inputSchema is already JSON-Schema-shaped.
    return schema or {"type": "object", "properties": {}}


async def discover_tools() -> list[dict[str, Any]]:
    discovered: list[dict[str, Any]] = []
    for server_id, config in enabled_servers().items():
        child_env = os.environ.copy()
        child_env["PYTHONPATH"] = str(ROOT) + os.pathsep + child_env.get("PYTHONPATH", "")
        params = StdioServerParameters(
            command=config["command"], args=config["args"], env=child_env
        )
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.list_tools()
                    for tool in result.tools:
                        discovered.append({
                            "type": "function",
                            "function": {
                                "name": f"{server_id}__{tool.name}",
                                "description": f"[{config['name']}] {tool.description or tool.name}",
                                "parameters": _json_schema(tool.inputSchema),
                            },
                        })
        except Exception as exc:
            log_execution("MCP", "local", "error", server_name=server_id,
                          detail=f"Discovery failed: {exc}")
    return discovered


async def call_tool(qualified_name: str, arguments: dict[str, Any]) -> str:
    if "__" not in qualified_name:
        raise MCPToolError("Invalid tool name")
    server_id, tool_name = qualified_name.split("__", 1)
    servers = enabled_servers()
    if server_id not in servers:
        raise MCPToolError(f"MCP server is not enabled: {server_id}")
    config = servers[server_id]
    child_env = os.environ.copy()
    child_env["PYTHONPATH"] = str(ROOT) + os.pathsep + child_env.get("PYTHONPATH", "")
    params = StdioServerParameters(
        command=config["command"], args=config["args"], env=child_env
    )
    started = time.perf_counter()
    try:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool_name, arguments=arguments)
                parts = []
                for item in result.content:
                    if getattr(item, "text", None):
                        parts.append(item.text)
                    else:
                        parts.append(str(item))
                output = "\n".join(parts) or json.dumps(getattr(result, "structuredContent", {}))
                if getattr(result, "isError", False):
                    raise MCPToolError(output)
                duration = int((time.perf_counter() - started) * 1000)
                log_execution("MCP", "local", "success", qualified_name, server_id,
                              duration, output[:1500])
                return output
    except Exception as exc:
        duration = int((time.perf_counter() - started) * 1000)
        log_execution("MCP", "local", "error", qualified_name, server_id,
                      duration, str(exc))
        raise MCPToolError(str(exc)) from exc


def discover_tools_sync() -> list[dict[str, Any]]:
    return asyncio.run(discover_tools())


def call_tool_sync(name: str, arguments: dict[str, Any]) -> str:
    return asyncio.run(call_tool(name, arguments))
