"""Rate-limit (429) recovery in llm.py, tested with a fake server. No network, no quota used."""
import json
import sqlite3

import pytest
import requests

from finance_qa.llm import MAX_ATTEMPTS, LLMError, ask

GEMINI_OK = {
    "candidates": [{"content": {"parts": [{"text": "December 31 of the year you turn 71."}]}}],
    "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 9},
}
GEMINI_429 = {
    "error": {
        "code": 429,
        "message": "You exceeded your current quota",
        "details": [{"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "37s"}],
    }
}
GROQ_OK = {
    "choices": [{"message": {"content": "December 31 of the year you turn 71."}}],
    "usage": {"prompt_tokens": 80, "completion_tokens": 9},
}


def fake_response(status: int, body: dict, headers: dict | None = None) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(body).encode()
    response.headers.update(headers or {})
    return response


@pytest.fixture
def fake_server(monkeypatch):
    """Serve the queued responses in order, and record every sleep instead of sleeping."""
    queue: list[requests.Response] = []
    sleeps: list[float] = []
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr("finance_qa.llm.requests.post", lambda *args, **kwargs: queue.pop(0))
    monkeypatch.setattr("finance_qa.llm.time.sleep", sleeps.append)
    return queue, sleeps


def logged_rows(db) -> list[tuple]:
    with sqlite3.connect(db) as con:
        return con.execute("SELECT question_id, response, error FROM calls").fetchall()


def test_gemini_recovers_from_429(fake_server, tmp_path):
    queue, sleeps = fake_server
    queue += [fake_response(429, GEMINI_429), fake_response(200, GEMINI_OK)]

    result = ask("gemini", "When is the last RRSP contribution?", question_id="q14", db=tmp_path / "log.db")

    assert result.response == "December 31 of the year you turn 71."
    assert sleeps == [37.0]  # waited as long as Gemini's retryDelay asked
    assert logged_rows(tmp_path / "log.db") == [("q14", result.response, None)]


def test_groq_follows_retry_after_header(fake_server, tmp_path):
    queue, sleeps = fake_server
    queue += [fake_response(429, {}, {"Retry-After": "12"}), fake_response(200, GROQ_OK)]

    result = ask("groq", "When is the last RRSP contribution?", db=tmp_path / "log.db")

    assert result.output_tokens == 9
    assert sleeps == [12.0]


def test_gives_up_and_logs_after_max_attempts(fake_server, tmp_path):
    queue, sleeps = fake_server
    queue += [fake_response(429, GEMINI_429) for _ in range(MAX_ATTEMPTS)]

    with pytest.raises(LLMError, match="429"):
        ask("gemini", "When is the last RRSP contribution?", question_id="q14", db=tmp_path / "log.db")

    assert len(sleeps) == MAX_ATTEMPTS - 1  # no sleep after the last attempt
    [(question_id, response, error)] = logged_rows(tmp_path / "log.db")
    assert (question_id, response) == ("q14", None)
    assert f"attempt {MAX_ATTEMPTS}: HTTP 429" in error
