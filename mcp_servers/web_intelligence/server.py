from __future__ import annotations

import ipaddress
import re
import socket
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("AgentForge Web Intelligence")
USER_AGENT = "AgentForge/0.1 (+local research assistant)"


def _is_public_host(host: str) -> bool:
    if host.lower() in {"localhost", "localhost.localdomain"} or host.lower().endswith(".local"):
        return False
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(host, None)}
    except socket.gaierror:
        return False
    if not addresses:
        return False
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not ip.is_global:
            return False
    return True


def _clean_text(html: str, max_chars: int = 12000) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for node in soup(["script", "style", "noscript", "svg", "header", "footer", "nav"]):
        node.decompose()
    text = re.sub(r"\n{3,}", "\n\n", soup.get_text("\n", strip=True))
    return text[:max_chars]


def _web_search(query: str, max_results: int = 5) -> list[dict[str, str]]:
    max_results = max(1, min(int(max_results), 8))
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        return [{"title": r.get("title", ""), "url": r.get("href", ""),
                 "snippet": r.get("body", "")} for r in results]
    except Exception as exc:
        return [{"error": f"Search provider failed: {exc}",
                 "hint": "Check network access or configure an alternative search provider."}]


@mcp.tool()
def web_search(query: str, max_results: int = 5) -> list[dict[str, str]]:
    """Search the public web. Canonical tool name: web_intelligence__web_search."""
    return _web_search(query, max_results)


@mcp.tool()
def search(query: str, max_results: int = 5) -> list[dict[str, str]]:
    """Alias for web_search. Use this for general web searches. Qualified tool name: web_intelligence__search."""
    return _web_search(query, max_results)


@mcp.tool()
def scrape_url(url: str, max_chars: int = 12000) -> dict[str, str]:
    """Fetch a public HTTP(S) page and extract readable text. Avoid private or local network URLs."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Only valid public HTTP(S) URLs are allowed")
    host = parsed.hostname.lower()
    if not _is_public_host(host):
        raise ValueError("Private, local or unresolved network targets are not allowed")
    current_url = url
    response = None
    for _ in range(6):
        current = urlparse(current_url)
        current_host = (current.hostname or "").lower()
        if current.scheme not in {"http", "https"} or not _is_public_host(current_host):
            raise ValueError("Redirect to private, local or unresolved network target blocked")
        response = requests.get(current_url, headers={"User-Agent": USER_AGENT}, timeout=15,
                                allow_redirects=False, stream=True)
        if response.is_redirect or response.is_permanent_redirect:
            location = response.headers.get("Location")
            response.close()
            if not location:
                raise ValueError("Redirect response did not include a destination")
            from requests.compat import urljoin
            current_url = urljoin(current_url, location)
            continue
        response.raise_for_status()
        content_length = response.headers.get("Content-Length")
        if content_length and int(content_length) > 3_000_000:
            response.close()
            raise ValueError("Page is larger than the 3 MB extraction limit")
        body = response.raw.read(3_000_001, decode_content=True)
        response.close()
        if len(body) > 3_000_000:
            raise ValueError("Page is larger than the 3 MB extraction limit")
        encoding = response.encoding or "utf-8"
        html = body.decode(encoding, errors="replace")
        soup = BeautifulSoup(html, "html.parser")
        title = soup.title.string.strip() if soup.title and soup.title.string else current_url
        return {"url": current_url, "title": title,
                "content": _clean_text(html, max(1000, min(int(max_chars), 20000)))}
    raise ValueError("Too many redirects")


@mcp.tool()
def find_in_page(url: str, pattern: str, max_matches: int = 5) -> dict:
    """Find occurrences of a word or phrase on a public webpage. Qualified tool name: web_intelligence__find_in_page."""
    if not pattern or not pattern.strip():
        raise ValueError("pattern must not be empty")
    page = scrape_url(url, max_chars=20000)
    content = page["content"]
    matches = []
    for match in re.finditer(re.escape(pattern.strip()), content, flags=re.IGNORECASE):
        start = max(0, match.start() - 180)
        end = min(len(content), match.end() + 220)
        matches.append({
            "match": content[match.start():match.end()],
            "context": content[start:end],
        })
        if len(matches) >= max(1, min(int(max_matches), 10)):
            break
    return {
        "url": page["url"],
        "title": page["title"],
        "pattern": pattern,
        "count_returned": len(matches),
        "matches": matches,
        "found": bool(matches),
    }


@mcp.tool()
def research_sources(topic: str, max_results: int = 5) -> dict:
    """Find public web sources for a research topic; returns source metadata for follow-up scraping."""
    return {"topic": topic, "results": _web_search(topic, max_results)}


if __name__ == "__main__":
    mcp.run(transport="stdio")
