from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from .web import get_response, FetchError

PAGES_DIR = Path("cache") / "pages"

USER_AGENT = "finance-qa-audit/0.1 (educational project)"

_robots: dict[str, RobotFileParser] = {}


def page_path(url: str) -> Path: 
    identifier = url.removeprefix("https://").rstrip("/").replace("/", "_")
    identifier_html = identifier if identifier.endswith(".html") else identifier + ".html"
    return PAGES_DIR / identifier_html


def is_allowed(url) -> bool: 

    # Check if the robots element is already saved
    site: str = urlsplit(url).netloc

    # If it is, use it
    if _robots.get(site): 
        parser = _robots.get(site)

    # If not, fetch it
    else: 
        response = get_response(f"https://{site}/robots.txt", headers={"User-Agent": USER_AGENT})
        parser = RobotFileParser()
        parser.parse(response.text.splitlines())

        _robots[site] = parser

    return parser.can_fetch(USER_AGENT, url)


def fetch_page(url) -> str: 

    path = page_path(url)

    if path.exists(): 
        return path.read_text(encoding="utf-8")

    else: 
        if not is_allowed(url): 
            raise FetchError(f"url {url!r}: robots.txt restricts access")
        response = get_response(url, headers={"User-Agent": USER_AGENT})
        response.encoding="utf-8"

        html = response.text.replace("\r\n", "\n")

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding="utf-8")
        return html