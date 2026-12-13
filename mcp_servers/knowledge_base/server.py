from mcp.server.fastmcp import FastMCP
from app.storage.database import save_knowledge, search_knowledge as db_search_knowledge

mcp = FastMCP("AgentForge Knowledge Base")

@mcp.tool()
def save_research(title: str, content: str, source_url: str = "") -> dict:
    """Save a research note and optional source URL to the local knowledge base."""
    if not title.strip() or not content.strip():
        raise ValueError("Title and content are required")
    item_id = save_knowledge(title, content, source_url or None)
    return {"saved": True, "id": item_id, "title": title}

@mcp.tool()
def search_knowledge(query: str, limit: int = 5) -> list[dict]:
    """Search saved research notes using keyword matching."""
    return search_knowledge_store(query, limit)

def search_knowledge_store(query: str, limit: int):
    return db_search_knowledge(query, max(1, min(int(limit), 10)))

if __name__ == "__main__":
    mcp.run(transport="stdio")
