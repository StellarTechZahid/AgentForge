# Development guide

## Add a new MCP server

1. Create `mcp_servers/<server_id>/server.py`.
2. Instantiate `FastMCP("Descriptive server name")`.
3. Expose typed functions with `@mcp.tool()` and useful docstrings.
4. End with `mcp.run(transport="stdio")`.
5. Register the process in `app/mcp/registry.py`.
6. Restart Streamlit and verify the tools in MCP Registry.

Tool names are qualified as `<server_id>__<tool_name>` before being passed to Groq. This prevents collisions between servers.

## Add a model provider

Implement a provider adapter with the same conceptual contract as the Groq adapter: accept chat history and JSON-schema tools, return assistant content and tool-call requests. Keep MCP client code independent from provider-specific message formats.

## Data model

SQLite tables: `conversations`, `messages`, `executions`, `knowledge`, `approvals`.

## Test strategy

- Unit tests: database, validation, provider schema conversion.
- MCP tests: server initialize, list tools, invoke tools.
- Integration tests: agent tool-call loop with mocked model responses.
- Acceptance tests: run the Docker app, issue research prompt, verify citations and persisted execution trace.
