# finance-qa-audit

An audit system for how accurately AI models answer questions about Canadian personal finance: TFSAs, RRSPs, FHSAs and Bank of Canada interest rates. Model answers are graded against a hand-checked dataset sourced from Canada.ca and the Bank of Canada.

## What's in it

- **Dataset:** 27 finance questions with verified answers and source URLs ([`data/questions.csv`](data/questions.csv)), plus field-level gold facts for each source page ([`data/gold_facts.json`](data/gold_facts.json)).
- **Data pipeline:** a polite fetcher for Canada.ca pages (respects robots.txt, adds delays, caches pages) and a Bank of Canada Valet API client, both feeding a SQLite database.
- **LLM wrapper:** calls Gemini and Groq over plain HTTP, retries rate-limited (429) requests, and logs every call to SQLite.
- **Structured extraction eval:** pulls account facts from the pages as Pydantic-validated JSON and scores them field by field.
- **RAG:** local embeddings (`all-MiniLM-L6-v2`), Chroma search, answers with citations, compared against answers without retrieval.
- **Agent:** a hand-written tool-calling loop over document search, rate lookup and a safe calculator, with a step cap. Search is also exposed as an MCP server.
- **Security:** an indirect prompt-injection test against the agent ([write-up](docs/injection_demo.md)).

## Results so far

| Eval | Result |
|---|---|
| Fact extraction, field-level accuracy | Gemini 95%, Groq 94% (main failure: invented facts) |
| Retrieval, source page in top 3 | 27 of 27 questions |
| RAG answers | Gemini 18 cited, 9 declined; Groq 21 cited, 6 declined (no-retrieval vs RAG comparison in [`data/rag_vs_baseline.md`](data/rag_vs_baseline.md)) |
| Agent, multi-step questions | 10 of 10 correct |
| Prompt injection | 0 of 36 attacks succeeded |

Small samples, so read these as rough signals, not benchmarks.

## Setup

Requires Python 3.12+ (developed on 3.14).

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt   # installs CPU-only PyTorch
```

API keys go in a `.env` file in the project root (never commit it). Free tiers are enough:

```
GEMINI_API_KEY=...
GROQ_API_KEY=...
```

Or run everything in Docker:

```bash
docker compose run --rm app run-all
```

## Usage

```bash
python -m finance_qa.cli --help                                   # all commands
python -m finance_qa.cli run-all                                  # fetch rates and pages, build the database
python -m finance_qa.cli run-questions data/questions.csv --provider groq
python -m finance_qa.cli score                                    # score extracted facts against the gold standard
python -m finance_qa.cli retrieval-eval data/questions.csv --backend chroma
python -m finance_qa.injection_demo --attack fact --force-retrieval
pytest
```

The MCP server runs over stdio and can be added to Claude Code with:

```bash
claude mcp add finance-qa -- /path/to/.venv/bin/python -m finance_qa.mcp_server
```

## Layout

```
finance_qa/     package: fetching, database, LLM wrapper, extraction, scoring, RAG, agent, MCP server
data/           dataset, gold facts and committed eval results
cache/          cached copies of the source pages (attribution in cache/SOURCES.md)
queries/        SQL queries over the database
docs/           write-ups
tests/          pytest suite
```

## Sources

Page content is from Canada.ca (Canada Revenue Agency) and the Bank of Canada, used under their terms for non-commercial reproduction. See [`cache/SOURCES.md`](cache/SOURCES.md). This project is not affiliated with either organization, and nothing in it is financial advice.
