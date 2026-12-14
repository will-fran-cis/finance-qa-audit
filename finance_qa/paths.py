"""Where cached pages and their text live. No third-party imports, so the MCP server
image can use these without the fetcher's dependencies (requests, BeautifulSoup)."""
from pathlib import Path

PAGES_DIR = Path("cache") / "pages"
TEXT_DIR = Path("cache") / "text"


def page_path(url: str) -> Path:
    identifier = url.removeprefix("https://").rstrip("/").replace("/", "_")
    identifier_html = identifier if identifier.endswith(".html") else identifier + ".html"
    return PAGES_DIR / identifier_html


def text_path(url: str) -> Path:
    return TEXT_DIR / page_path(url).with_suffix(".txt").name
