from pathlib import Path

PAGES_DIR = Path("cache") / "pages"

def page_path(url: str) -> Path: 
    identifier = url.removeprefix("https://").rstrip("/").replace("/", "_")
    identifier_html = identifier if identifier.endswith(".html") else identifier + ".html"
    return PAGES_DIR / identifier_html