"""Call Gemini and Groq through one function, and log every call to SQLite."""
import json
import math
import sqlite3
import time
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import requests

from .config import get_key

MODELS = {
    # Flash-lite: higher free-tier rate limits than gemini-3.5-flash (used before 2026-12-08)
    "gemini": "gemini-3.5-flash-lite",
    "groq": "openai/gpt-oss-120b",
}
LOG_DB = Path("data") / "llm_calls.db"
TIMEOUT = 60
MAX_ATTEMPTS = 4
MAX_WAIT = 60

class LLMError(Exception):
    pass


@dataclass
class LLMResult:
    provider: str
    model: str
    prompt: str
    temperature: float
    response: str
    seconds: float
    input_tokens: int | None
    output_tokens: int | None


def server_delay(response: requests.Response | None) -> str | None:
    """The wait the server asked for, as text, or None if it didn't say.

    Groq sends a Retry-After header ("12"). Gemini sends no header, but puts a
    RetryInfo entry in the JSON error body ({"retryDelay": "37s"}).
    """
    if response is None:
        return None
    if "retry-after" in response.headers:
        return response.headers["retry-after"]
    try:
        details = response.json()["error"]["details"]
        for detail in details:
            if detail.get("@type", "").endswith("RetryInfo"):
                return detail["retryDelay"].removesuffix("s")
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return None


def wait_seconds(response: requests.Response | None, attempt: int) -> float:
    """How long to wait before the next attempt.

    response is None when the request timed out or could not connect.
    attempt counts from 0.
    """
    retry_time = server_delay(response)

    # Follow the server's delay if it's a usable number, else back off 1s, 2s, 4s
    wait = 2 ** attempt
    if retry_time is not None:
        try:
            wait = float(retry_time)
        except ValueError:
            pass
        if math.isnan(wait):
            wait = 2 ** attempt

    # Never negative (sleep would crash), never longer than MAX_WAIT
    return min(max(wait, 0), MAX_WAIT)


def post_json(url: str, headers: dict[str, str], body: dict) -> dict:
    """POST body as JSON and return the JSON reply, retrying on 429, 5xx and timeouts."""
    problems: list[str] = []

    for attempt in range(MAX_ATTEMPTS):
        response = None
        try:
            response = requests.post(url, headers=headers, json=body, timeout=TIMEOUT)
        except (requests.Timeout, requests.ConnectionError) as err:
            problems.append(f"attempt {attempt + 1}: {type(err).__name__}")
        else:
            if response.status_code == 200:
                return response.json()
            problems.append(f"attempt {attempt + 1}: HTTP {response.status_code}: {response.text[:2000]}")
            # Bad request, bad key, unknown model: retrying won't help
            if response.status_code != 429 and response.status_code < 500:
                break

        if attempt < MAX_ATTEMPTS - 1:
            time.sleep(wait_seconds(response, attempt))

    raise LLMError("\n".join(problems))


def call_gemini(prompt: str, model: str, temperature: float,
                schema: dict | None = None) -> tuple[str, int | None, int | None]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    headers = {"x-goog-api-key": get_key("GEMINI_API_KEY")}
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": temperature},
    }
    if schema:
        # Constrain the reply to JSON matching the schema
        body["generationConfig"] |= {"responseMimeType": "application/json", "responseJsonSchema": schema}
    data = post_json(url, headers, body)

    candidate = data.get("candidates", [{}])[0]
    parts = candidate.get("content", {}).get("parts", [])
    if not parts:
        raise LLMError(f"no answer (finishReason: {candidate.get('finishReason')})")
    text = "".join(part.get("text", "") for part in parts)

    usage = data.get("usageMetadata", {})
    # Thinking tokens are billed as output, so count them as output
    output = usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0)
    return text, usage.get("promptTokenCount"), output or None


def call_groq(prompt: str, model: str, temperature: float,
              schema: dict | None = None) -> tuple[str, int | None, int | None]:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {get_key('GROQ_API_KEY')}"}
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
    }
    if schema:
        body["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": schema.get("title", "response"), "schema": schema},
        }
    data = post_json(url, headers, body)

    text = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    return text, usage.get("prompt_tokens"), usage.get("completion_tokens")


CALLERS = {"gemini": call_gemini, "groq": call_groq}


def create_log_table(con: sqlite3.Connection) -> None:
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS calls (
            id INTEGER PRIMARY KEY,
            created_at TEXT NOT NULL,
            question_id TEXT,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            prompt TEXT NOT NULL,
            temperature REAL NOT NULL,
            response TEXT,
            seconds REAL NOT NULL,
            input_tokens INTEGER,
            output_tokens INTEGER,
            error TEXT,
            schema TEXT,
            retrieved TEXT
        )
        """
    )
    # Logs created before Days 7 and 8 lack these columns, so add them
    columns = {row[1] for row in con.execute("PRAGMA table_info(calls)")}
    for column in ("schema", "retrieved"):
        if column not in columns:
            con.execute(f"ALTER TABLE calls ADD COLUMN {column} TEXT")


def log_call(db: Path, row: dict) -> None:
    db.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db)) as con, con:
        create_log_table(con)
        columns = ", ".join(row)
        placeholders = ", ".join("?" for _ in row)
        con.execute(f"INSERT INTO calls ({columns}) VALUES ({placeholders})", list(row.values()))


def ask(provider: str, prompt: str, temperature: float = 1.0,
        model: str | None = None, question_id: str | None = None,
        schema: dict | None = None, retrieved: list[str] | None = None,
        db: Path = LOG_DB) -> LLMResult:
    """Send one prompt to one provider. Every call is logged, including failures.

    question_id links the call to a row in questions.csv (None for ad-hoc prompts).
    schema is a JSON schema: the reply must be JSON matching it. Its title is logged.
    retrieved lists the ids of the chunks put in the prompt (RAG), logged one per line.
    """
    model = model or MODELS[provider]
    row = {
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "question_id": question_id,
        "provider": provider,
        "model": model,
        "prompt": prompt,
        "temperature": temperature,
        "schema": schema.get("title") if schema else None,
        "retrieved": "\n".join(retrieved) if retrieved else None,
    }

    start = time.perf_counter()
    try:
        text, input_tokens, output_tokens = CALLERS[provider](prompt, model, temperature, schema)
    except LLMError as err:
        log_call(db, row | {"seconds": time.perf_counter() - start, "error": str(err)})
        raise

    seconds = time.perf_counter() - start
    log_call(db, row | {"response": text, "seconds": seconds,
                        "input_tokens": input_tokens, "output_tokens": output_tokens})
    return LLMResult(provider, model, prompt, temperature, text, seconds, input_tokens, output_tokens)


def chat_with_tools(messages: list[dict], tools: list[dict], temperature: float = 0.0,
                    question_id: str | None = None, db: Path = LOG_DB) -> dict:
    """One step of a tool-using conversation with Groq. Returns the assistant's message.

    The reply either has "tool_calls" (the model wants tools run) or only "content"
    (its final answer). Every step is logged: the prompt column holds the messages
    so far as JSON, the response column the reply.
    """
    model = MODELS["groq"]
    body = {"model": model, "messages": messages, "tools": tools, "temperature": temperature,
            "reasoning_effort": "low"}  # fewer thinking tokens: the free tier allows 8000 tokens a minute
    row = {
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "question_id": question_id, "provider": "groq", "model": model,
        "prompt": json.dumps(messages), "temperature": temperature, "schema": "tools",
    }
    start = time.perf_counter()
    try:
        data = post_json("https://api.groq.com/openai/v1/chat/completions",
                         {"Authorization": f"Bearer {get_key('GROQ_API_KEY')}"}, body)
    except LLMError as err:
        log_call(db, row | {"seconds": time.perf_counter() - start, "error": str(err)})
        raise

    message = data["choices"][0]["message"]
    # Keep only what the API accepts back in the next request
    reply = {"role": "assistant", "content": message.get("content") or ""}
    if message.get("tool_calls"):
        reply["tool_calls"] = message["tool_calls"]
    usage = data.get("usage", {})
    log_call(db, row | {"seconds": time.perf_counter() - start, "response": json.dumps(reply),
                        "input_tokens": usage.get("prompt_tokens"),
                        "output_tokens": usage.get("completion_tokens")})
    return reply
