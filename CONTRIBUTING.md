# Contributing

Thanks for considering a contribution to AgentForge.

## Local setup

1. Create and activate a Python 3.11+ virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and configure `GROQ_API_KEY` for live model use.
4. Run `pytest -q` and `python -m compileall -q app mcp_servers app.py`.
5. Start the app with `streamlit run app.py`.

## Pull requests

- Keep changes focused and document user-visible behavior.
- Add or update tests for changed behavior.
- Never include secrets, local databases, virtual environments, or generated caches.
- Clearly document security implications for new MCP tools, especially tools with side effects.
