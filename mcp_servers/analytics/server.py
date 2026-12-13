from mcp.server.fastmcp import FastMCP
from app.storage.database import list_executions, list_approvals, create_approval

mcp = FastMCP("AgentForge Analytics")

@mcp.tool()
def get_execution_history(limit: int = 20) -> list[dict]:
    """Retrieve recent MCP and AI execution events."""
    return list_executions(max(1, min(int(limit), 100)))

@mcp.tool()
def get_pending_approvals() -> list[dict]:
    """List operations waiting for human approval."""
    return list_approvals("pending")

@mcp.tool()
def request_human_approval(requested_tool: str, action_description: str, arguments_json: str) -> dict:
    """Create a review request for a proposed sensitive action; this does not execute that action."""
    import json
    try:
        arguments = json.loads(arguments_json)
    except json.JSONDecodeError as exc:
        raise ValueError("arguments_json must contain valid JSON") from exc
    if not isinstance(arguments, dict):
        raise ValueError("arguments_json must decode to a JSON object")
    approval_id = create_approval(
        requested_tool,
        {"description": action_description, "arguments": arguments}
    )
    return {"approval_id": approval_id, "status": "pending", "message": "Awaiting human review. No action was executed."}

if __name__ == "__main__":
    mcp.run(transport="stdio")
