# AgentForge

**A local-first, Dockerized AI workspace demonstrating MCP-based tool discovery and execution with Groq.**

AgentForge connects a Groq-powered agent to independently running MCP servers over STDIO. The agent discovers tool schemas at runtime, translates them into Groq function-calling definitions, executes requested tools through MCP, and returns a traceable answer.

## Release 0.1 capabilities

- Streamlit dashboard with AI chat workspace and reloadable saved conversations.
- Groq chat-completions integration with iterative tool calling.
- Dynamic MCP tool discovery through the official Python MCP SDK.
- Three independent STDIO MCP servers: Web Intelligence, Knowledge Base, and Analytics.
- SQLite persistence for conversations, messages, knowledge, approvals and execution logs.
- Dockerfile, Docker Compose, GitHub Actions CI, issue templates, security policy and automated tests.

> This is a portfolio-grade MVP foundation, not a hardened multi-tenant SaaS product. Authentication, OAuth-protected remote MCP, PostgreSQL/pgvector, Redis workers, true approval-gated write execution, and production observability remain extension milestones.

## Quick start (Windows + Docker)

1. Copy `.env.example` to `.env`.
2. Set `GROQ_API_KEY` in `.env` (get one at https://console.groq.com/keys).
3. Run `docker compose up --build`.
4. Open http://localhost:8501.
5. Stop with Ctrl+C or `docker compose down`.

Never commit `.env` or expose API keys.

## Local Python setup

```powershell
py -3 -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

## Example prompts

- Search the web for the official Model Context Protocol documentation and summarize its building blocks.
- Find three articles about MCP security and compare their recommendations.
- Save a concise explanation of MCP tools, resources and prompts to my knowledge base.
- Search my knowledge base for MCP security.
- Show me recent execution history.

## Architecture

```text
Browser -> Streamlit UI -> Groq Agent -> MCP Client Manager
                                      |-> Web Intelligence MCP Server
                                      |-> Knowledge Base MCP Server
                                      |-> Analytics MCP Server
All application state -> SQLite
```

The MCP servers run as local STDIO subprocesses. AgentForge discovers tool schemas dynamically and supports bounded iterative tool calling.

## Tests

```bash
python -m compileall -q app mcp_servers app.py
pytest -q
```

See `docs/ARCHITECTURE.md`, `docs/DEVELOPMENT.md`, and `docs/TESTING.md` for details.
