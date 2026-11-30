import re
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString

from .fetch import fetch_page, page_path
from .web import FetchError

TEXT_DIR = Path("cache") / "text"

# Elements inside <main> that hold no readable content
REMOVE = ["script", "style", "noscript", "nav", "svg", "template"]

# Elements that start on their own line. Others, such as links and bold text,
# are part of a sentence and must stay on the same line.
BLOCKS = ["address", "article", "aside", "blockquote", "button", "caption", "dd", "details",
          "div", "dl", "dt", "figcaption", "figure", "footer", "h1", "h2", "h3", "h4", "h5",
          "h6", "header", "li", "ol", "p", "section", "summary", "table", "ul"]


class CleanError(Exception):
    pass


def html_to_text(html: str) -> str:
    """Return the readable text of a page's <main> element, one block per line."""
    main = BeautifulSoup(html, "html.parser").find("main")
    if main is None:
        raise CleanError("page has no <main> element")

    for tag in main.find_all(REMOVE):
        tag.decompose()

    # Line breaks inside the HTML source mean nothing, so make them spaces.
    # The type check skips comments, which would otherwise become visible text.
    for string in main.find_all(string=True):
        if type(string) is NavigableString:
            string.replace_with(re.sub(r"\s+", " ", string))

    # Keep each table row on one line, so values stay next to their labels
    for row in main.find_all("tr"):
        cells = [" ".join(cell.get_text(" ").split()) for cell in row.find_all(["th", "td"])]
        row.replace_with("\n" + " | ".join(cells) + "\n")

    for tag in main.find_all("br"):
        tag.replace_with("\n")
    for tag in main.find_all(BLOCKS):
        tag.insert_before("\n")
        tag.insert_after("\n")

    lines = [" ".join(line.split()) for line in main.get_text().splitlines()]
    return "\n".join(line for line in lines if line) + "\n"


def text_path(url: str) -> Path:
    return TEXT_DIR / page_path(url).with_suffix(".txt").name


def save_texts(urls: list[str]) -> dict[str, str]:
    """Save each page's text. Return the failures as {url: message}."""
    failures: dict[str, str] = {}
    for url in urls:
        try:
            text = html_to_text(fetch_page(url))
        except (FetchError, CleanError) as err:
            failures[url] = str(err)
            continue
        path = text_path(url)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return failures
