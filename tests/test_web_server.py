from __future__ import annotations

import pytest
pytest.importorskip("mcp")
from mcp_servers.web_intelligence.server import scrape_url


def test_scrape_rejects_non_http_url():
    with pytest.raises(ValueError):
        scrape_url("file:///etc/passwd")


def test_scrape_rejects_localhost():
    with pytest.raises(ValueError):
        scrape_url("http://127.0.0.1/admin")
