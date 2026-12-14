from finance_qa.valet import split_by_year
from finance_qa.fetch import fetch_page
from finance_qa.paths import page_path
from finance_qa.web import FetchError, get_response
from finance_qa.clean import html_to_text
import pytest

class FakeResponse: 
    def __init__(self, status_code): 
        self.status_code = status_code


def test_split_by_year(): 
    assert (split_by_year("2024-06-15", "2026-02-10") ==
            [("2024-06-15", "2024-12-31"), 
             ("2025-01-01", "2025-12-31"), 
             ("2026-01-01", "2026-02-10")])


def test_split_by_year_reversed(): 
    with pytest.raises(ValueError): 
        split_by_year("2026-02-10", "2024-06-15")


def test_page_path_urls(): 
    assert page_path("https://www.canada.ca/en/tfsa/eligibility.html") != page_path("https://www.canada.ca/en/fhsa/eligibility.html")


def test_page_path_urls_slash(): 
    assert str(page_path("https://www.canada.ca/en/fhsa/eligibility.html/")).endswith(".html")


def test_html_to_text():
    html = """
    <nav>Site menu</nav>
    <main>
        <script>var x = 1;</script>
        <nav>On this page</nav>
        <h1>TFSA limits</h1>
        <p>See the <a href="/room">contribution
        room</a> page.</p>
    </main>
    """

    assert html_to_text(html) == "TFSA limits\nSee the contribution room page.\n"


def test_404_fails(monkeypatch): 
    calls = []

    def fake_get(url, **kwargs): 
        calls.append(url)
        return FakeResponse(404)

    monkeypatch.setattr("finance_qa.web.requests.get", fake_get)

    with pytest.raises(FetchError, match="404"): 
        get_response("https://example.com")

    assert len(calls) == 1



def test_503_fails(monkeypatch): 
    calls = []

    def fake_get(url, **kwargs): 
        calls.append(url)
        return FakeResponse(503)

    monkeypatch.setattr("finance_qa.web.requests.get", fake_get)
    monkeypatch.setattr("finance_qa.web.time.sleep", lambda seconds: None)

    with pytest.raises(FetchError, match="503"): 
        get_response("https://example.com")

    assert len(calls) == 4


def test_503_dupe(monkeypatch): 
    calls = []

    def fake_get(url, **kwargs): 
        calls.append(url)
        if len(calls) == 1: 
            return FakeResponse(503)
        return FakeResponse(200)

    monkeypatch.setattr("finance_qa.web.requests.get", fake_get)
    monkeypatch.setattr("finance_qa.web.time.sleep", lambda seconds: None)

    assert(get_response("https://example.com").status_code == 200)
    assert len(calls) == 2


def test_offline(monkeypatch, tmp_path):
    url = "https://example.com/page.html"

    def fake_get(url, **kwargs):
        raise AssertionError("used the network")

    monkeypatch.setattr("finance_qa.web.requests.get", fake_get)
    monkeypatch.setattr("finance_qa.paths.PAGES_DIR", tmp_path)
    page_path(url).write_text("<html>saved</html>", encoding="utf-8")

    assert fetch_page(url) == "<html>saved</html>"
