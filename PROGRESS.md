# Progress and Context

This file supplements CLAUDE.md. Read it at the start of every session.

---

## About Will

- First-year engineering student at Queen's University (Smith Engineering), home on break until January.
- Built and launched UniFunder (a Canadian scholarship-finding platform; Next.js, Supabase, Vercel) solo, with heavy AI assistance. Comfortable with Git and the general shape of web apps.
- Setup: Windows laptop (Lenovo) with WSL2 Ubuntu, Python 3.14.4, VS Code connected via the WSL extension. Repo at `~/projects/finance-qa-audit`, pushed to GitHub over SSH. Claude Pro (Claude Code included, no API access). Free API keys for Gemini and Groq live in `.env`.

## Goals

1. **Durable technical skill** and understanding that cannot be replicated by someone who only prompts AI. 
2. **An internship at Forum AI**, an AI evaluation company. Forum grades AI models on high-stakes topics using domain experts, and trains AI judges calibrated to agree with those experts. Days 10 to 12 of the plan mirror this work.
3. **Long-term: a scalable business** (agency or startup), likely in AI evals or agent security. His past ventures failed on finding customers, not on building, so the business skills on Day 13 matter as much as the technical ones.

## How to teach Will

- Explain what each command or piece of code does, and why, before he runs it. Break down flags and syntax piece by piece. He does not want to follow steps blindly.
- He asks deep "why" questions. Answer them with concrete examples, and when an abstraction is not clicking, show a simplified implementation he can run. (Examples that worked: a plain-Python `sorted` to explain `key=`; a plain-Python `list()` and `DictReader` to explain iterators.)
- When he hits an error, have him read it first. Explain what the error message means rather than just giving the fix.
- Practice problems: one file per problem in `practice/dayN/`, spec in comments, expected output included. Base them on the assigned docs chapters, not only on what he asked about. Claude creates the files as they go.
- Concise and direct. No em dashes. No decorative formatting.
- Never edit his code files unless he explicitly asks (comments/formatting only when asked).
- Security habits: never read, print or ask for the contents of `.env`. Remind him that keys never go in code, chat, or commits.

---

## Status

- **Day 0: complete.** WSL2 Ubuntu installed (sparse VHD left off; Microsoft disabled it due to corruption risk). Git identity set, SSH key added to GitHub, fingerprint verified, repo pushed with upstream set. Claude Code installed natively in WSL, PATH fixed, tutor output style working. API keys in `.env`, confirmed ignored with `git check-ignore`.
- **Day 1: complete (2026-11-25).** Checkpoint passed. Day 1 quiz (taken start of Day 2): about 3/5. Solid on for/else, lambda key arity. Gaps: exhausted iterators (said a used-up reader loops once, not zero times); mutable default (knew the symptom, not that the default is created once at def time, and didn't give the None fix); `.get()` returning None. Re-check these in the Day 2 quiz.
- **Day 2: complete (2026-11-28), marked done at Will's request.** Block 1. Ch. 6 read (asked about the REPL vs scripts, `__name__`, `sys.argv`). Ch. 6 practice `practice/day2/p01` to `p04` done. Needed extra explanation: import caching (`sys.modules`, module top level runs once), what `from . import X` searches (package `__init__` names and submodules, never sibling contents), why `python3 bank/accounts.py` fails but `-m bank.accounts` works (no parent package, `sys.path[0]`). Ch. 8 read, practice p05 to p08 done (skipped the written questions). Ch. 8 sticking points: raised and then caught his own exception inside `check_row` (fixed: the checker raises, the caller catches); looped over the row's keys to find missing keys; used `.get()` inside `try` so nothing ever raised; chained into `KeyError` instead of `ValueError` (the point of translating the error). Pushed back on trusting exceptions over `if` checks; agreed `in` checks are fine for dicts, `try` matters for `int()`/`open()`. Ch. 9.1 to 9.5 read; p09 and p11 done (Part B demos skipped), p10 (class vs instance variables) skipped. Ch. 9 sticking points: hard-coded values in `describe` instead of `self.owner`; bare `owner` inside a method (NameError); passed `self` explicitly to `super().__init__`; positional argument order across child/parent `__init__` (fixed with keyword args); `room -= amount` instead of `self.room`; positional argument after keyword. Ch. 12 read. Block 2 done: `.venv` created, pytest installed, `requirements.txt` written, `.venv/` ignored. The VS Code Python extension was missing on the WSL side (explained what it adds). Read dataclasses (p12 done, experiments skipped), mypy cheat sheet (no problem, by choice), pytest (p13/p14 done: found the planted comma bug from test output, all pass). Needed help: what `default_factory` does and why `str` defaults don't need it (immutability); arrange/act/assert with `tmp_path`; a KeyError from a space in a CSV header. Declined to fix weak tests: `match="3"` (too loose), names like `test_dict_load_2`, multiple checks in one test. Raise these again in Block 4. argparse tutorial read.
- **Block 3 done.** `finance_qa/__init__.py` and `models.py` (Question dataclass) written by Will. Design choices (Will's): strict loading (any bad row means raise), ValidationError carries a message string only, all problems collected and reported together, header checked first and fails fast. `loader.py`: Will wrote the first version (structure right; bugs: `dataclass.fields`, loop outside `with`, `append` vs `extend`, duplicate ids never added and raised early, `None.strip()` on short rows, no difficulty check, list passed as the message). **Claude wrote the fixed `loader.py` at Will's explicit request (2026-11-27)**, overriding the tutor rule: he said this unit is for understanding, not mastery. Loads 27 rows; `bad_questions.csv` gives 11 problems (Day 1 counted 12 because it double-reported row 11's blank difficulty). `export.py` written by Claude at Will's request (`filter_by_topic`, `write_json` with `asdict`). `summary.py` (`count_by`) written by Will (needed help: field name vs field value; `getattr`). `cli.py`: Will built the argparse parser and the first branches (needed help: copying the example verbatim, reading values off `args`, `required=True` on positionals, passing the path instead of the questions to `count_by`, `.strip` without parentheses, `except Exception` hiding errors). **Claude wrote the final `cli.py` at Will's explicit request (2026-11-28)** and also fixed `summary.py` (removed a check against topic values) and `export.py` (removed a `try` that replaced OSError with a generic Exception). `main(argv)` returns an exit code, so tests can call it directly. All CLI commands verified. Block 3 done.
- **Block 4 done.** Claude made `tests/data/` (12 CSVs, one planted problem each) at Will's request. Will wrote 5 tests (ran plain `pytest` first and hit ModuleNotFoundError; tested the loader through `main()` and added a temporary `raise` in `cli.py` to make that work; the export test could pass with an empty result). **Claude rewrote the tests at Will's request (2026-11-28)**: the loader is tested directly with exact `match=`, the export test checks the count, plus a CLI exit-code test with `capsys`. 6 pass with `python -m pytest tests`. `header_only.csv` loads 0 questions without error (Will hasn't decided whether it should raise).
- **Block 5 done (by Will).** Fixed all 4 `broken.py` bugs; first pass used `float()` (printed `.0`) and missed the `range` end bug until prompted. Explained KeyError (str vs int key), IndexError (0 to n-1), TypeError (str amount).
- **Block 6:** tests pass (6), CLI commands work, `broken.py` fixed, package files and venv explained well. **Not answered:** why the `range` bug didn't crash, and why only `cli.py` prints. **End-of-day quiz skipped**, so the Day 1 gaps (used-up iterators, mutable default created once at def time with the `None` fix, `.get()` returning None) are still unconfirmed. Check them in passing on Day 3. Commit habits: commit packages while building them, and keep the `Day N:` prefix on messages.
- **Day 3: complete (2026-11-29).** MDN HTTP overview and requests quickstart read; series chosen: `V39079` (policy rate), `FXUSDCAD`. Block 2 step 1 (`fetch_observations`) written by Will (needed the quoted-keys `params` fix given directly). Step 2: Will wrote the first `get_json` (problem list, tuple `except`, `try`/`else`); **Claude rewrote the status handling, waits and final error in `get_json` at Will's explicit request (2026-11-29)**. Step 3: Will wrote the cache in `load_series` (needed help: `SERIES_DIR` as a `Path`, relative vs absolute path); **Claude added the 7-day date rule and cleanup at Will's request (2026-11-29)**. Step 4: Will wrote `split_by_year` and `fetch_history` (429 observations, same as one request). **Claude wrote `write_rates_csv` and the `rates` CLI command at Will's request (2026-11-29)**; `data/rates.csv` has 3510 rows from 2020-01-01 (both series). Block 2 done. Block 3 done by Will: `web.py` (shared retries, refactored out of `valet.py`) and `fetch.py` (`page_path`, `is_allowed`, `fetch_page`, `fetch_all`), all 16 pages cached. Sticking points: a bare annotation doesn't create a variable, forgetting `return`, returning errors instead of raising, `raise` indented inside the retry loop, code after a raising call being skipped. Block 4: **Claude wrote `clean.py` and the `pages` CLI command at Will's request (2026-11-29)**; he doesn't consider HTML parsing a skill he needs. 16 text files in `cache/text/`. Block 5: 9 tests in `tests/test_web_data.py`, 15 in total, no network. Will wrote 7; **Claude wrote `test_html_to_text` and `test_offline`** and added the `time.sleep` patches, at his request. Needed help: what a fake replaces and what is still really tested. Known weak test: `test_page_path_urls_slash` can't fail. Block 6: checkpoint passed. Explanations: solid on retries, timeouts, caching; needed help on raising vs returning an error string, robots.txt not being enforced, and what `monkeypatch` replaces. Quiz about 3/5. Day 1 gaps: mutable defaults **closed** (with the `None` fix), `.get()` vs `[]` **closed**, used-up iterators **still open** (third miss: said the loop runs for every element). Why only `cli.py` prints: knew single responsibility, not the testing reason. Didn't recall the `range` bug. Next: Day 4; re-check iterators with database cursors.
- **Day 4: moved on 2026-12-02, checkpoint not taken.** Block 1 (SQLBolt 1 to 12) done. **Claude wrote `notes/sqlite3.html` (docs summary) at Will's request.** Block 2: Will wrote `connect` and the first `create_tables` (columns, `NOT NULL`, `source_id` foreign key); **Claude fixed the drop order, added the `rates` two-column primary key and reformatted `db.py` at his request (2026-11-30)**. **Claude wrote the `INSERT INTO questions` statement in `load_sources_and_questions` at his request (2026-11-30)**; also `notes/map.html` (call map). Will wrote the sources loop, `load_rates` and the first `build_db`; **Claude fixed the `build-db` parser, names, imports and whitespace at his request (2026-11-30)**. Will added `BEGIN` and the first `try`/`except` in `build_db`; **Claude wrote the rest of the error handling (`closing`, separate messages, `ValidationError` in `load_rates`) at his request (2026-11-30)**. Block 2 done. Repeat gap: `[]` vs `.get()`, `break` vs `continue`. Skipped the iterator prediction, so that gap is still open. Design decision: drop and rebuild. Block 3: Will wrote queries 1 to 4 (4 needed the `LEFT JOIN ... IS NULL` pattern); **Claude fixed the series filter and rounding in query 5 at his request (2026-11-30)**; skipped query 6 (self-join). Sticking points: `!=` in `WHERE` vs no match at all, double quotes for text. Sticking points: when a column needs a foreign key, trailing comma in SQL. Block 4: pandas and matplotlib installed and in `requirements.txt`; Will skimmed "10 minutes to pandas" and chose to skip the pandas build, charts and Block 5 tests (no `db.py` tests yet). He says he is comfortable with SQL; the 5-query checkpoint is still owed, so the Day 4 tracker box stays unticked until he takes it or says to tick it. Pandas returns on Days 10 to 12 (accuracy tables).
- **Day 5: in progress (started 2026-12-03).** Block 1: read the Ubuntu command line tutorial. Claude wrote 5 practice problems; Will started p01 (used `grep -f` as "file to search", so grep read patterns from the CSV and hung waiting on stdin), then chose to skip terminal practice and had them deleted. Takeaways given: `grep [options] PATTERN FILE`; a command that hangs may be waiting for input (Ctrl+C); paths are relative to the current folder; Tab completion. Block 2: python-dotenv installed; Will wrote the first `config.py` (needed: missing `return`, `os.getenv` never raises, bare `except`, strip before checking) and put `load_dotenv()` in `cli.py`; **Claude wrote the final `get_key` at his request (2026-12-03)**. Chose not to add key-name constants. Block 3: Docker installed from Ubuntu packages, `hello-world` works. Will wrote the `Dockerfile` (`python:3.14-slim`, requirements before code, non-root `appuser` uid 1000, `ENTRYPOINT` on the CLI) and `.dockerignore`; fixes needed: `COPY` with no destination, relative `WORKDIR`, `__pycache__` only matching the root (needs `**/`), a typo. Image checks passed (no `.env`, runs as `appuser`). **Claude wrote `compose.yaml` at his request (2026-12-03)**: bind mounts for `data/` and `cache/`, optional `env_file`; tested with and without `.env`. Chose option B, a `run-all` CLI command. Will wrote the first version (path constants, his own `try` for loading questions); **Claude fixed the command name, the missing returns and exit-code checks, the `build_db` argument and `--start` validation at his request (2026-12-03)**. Will's decision: a failed page stops the run. Tested locally and in Docker on a scratch copy. Trial fresh clone: Docker created the missing `cache/` as root (`PermissionError`); **Claude fixed it with `cache/.gitkeep` and a `.gitignore` exception (d0dedf6)**. Rates then worked, but page fetches failed from both Docker and plain WSL (canada.ca timeouts, bankofcanada.ca 403), likely bot protection or rate limiting on their side. Will chose to wait and retry later rather than commit cached pages or change the stop-on-failure rule. No workarounds that fake a browser. Next: retry the fresh-clone checkpoint (check one robots.txt first), then the Day 5 review and quiz.

### Day 1 summary

- Practice: `practice/day1/p01` to `p05` (tutorial ch. 3, 4, 5, 7), all passing.
- Build: `assignments/day1/day1.py` loads `data/questions.csv`, validates (empty fields, topic, difficulty, https URL, unique ids), counts by topic and difficulty, exports valid rows to `data/clean_questions.json`. Checkpoint function `newJson` writes `assignments/checkpoint_fhsa.json` (7 FHSA questions).
- Test data: `data/bad_questions.csv` (10 rows, 12 known problems; only row 2 is clean).
- **Dataset provenance:** Will chose not to hand-label. Claude wrote `data/questions.csv` and verified every answer against its `source_url` on 2026-11-25. Derived answers were removed (q07, q16, q23), leaving 27 rows with id gaps kept on purpose. RATES rows reflect the Oct 28, 2026 Bank of Canada decision and go stale after the Dec 9, 2026 decision. Re-verify before Days 10 to 12.

### Concepts that needed extra explanation (check retention)

Day 1 reading:
- Positional vs keyword arguments, defaults. `*args` / `**kwargs`: collecting vs unpacking. `/` and `*` markers.
- Dicts: `.get()`, `.items()`. Lambdas and `key=` (the key function is called once per item, only for comparing).
- `str.format` vs f-strings. `with` / `as`, `encoding="utf-8"`.

Day 1 practice and build:
- `for`/`else` (else runs only if no `break`). Did not know loops could have `else`.
- `enumerate` with nested unpacking: `for i, (a, b) in enumerate(...)`.
- `*` / `**` in calls spread items into separate arguments (`enumerate(*x)` mistake, twice).
- Function parameters cannot unpack tuples; `sorted` calls `key(item)` with one argument.
- Mutable default arguments; `None` default pattern.
- Type annotations are not enforced at runtime; `X | None`, `list[tuple[str, float]]` (square brackets, not a call).
- File objects and `csv.DictReader` are single-use iterators; `list(reader)` does the append loop internally.
- `"   "` is truthy; `.strip()` before checking for empty.
- `git add .` is relative to the current directory.

### Habits to keep correcting

- camelCase names (`tagList`, `newResults`, `newJson`): use snake_case.
- Names that shadow built-ins or say nothing (`l`, `d`, `lis`, `dictionary`, `list`, `dict`).
- Spaces around `=` in keyword arguments; trailing whitespace.
- Using a conditional expression for side effects (`a.append(x) if c else b.append(x)`).
- Functions reading globals instead of taking parameters.

---

## Day 5 plan: Terminal, secrets, Docker, security basics

**Goal:** anyone can clone the repo and run the whole pipeline with one command, inside Docker, with no secrets in the repo or the image. About 6 to 7 hours.

**Setup facts (checked 2026-12-02):** Ubuntu 26.04 in WSL2 with systemd on, 4 GB RAM and 2 CPUs for WSL. Docker is not installed. Ubuntu's own packages are available (`docker.io` 29.1, `docker-compose-v2` 2.40, `docker-buildx` 0.30), so Docker Desktop is not needed. Git history scanned for Gemini, Groq and OpenRouter key patterns: none found; `.env` has never been committed.

### Block 1: Terminal (1 hour)
Read: Ubuntu, "The Linux command line for beginners" (https://ubuntu.com/tutorials/command-line-for-beginners).
- Navigation and files: `pwd`, `ls -la`, `cd`, `mkdir -p`, `cp`, `mv`, `rm` (no undo).
- Reading: `cat`, `less`, `head`, `tail`, `grep -rn`, `wc -l`, pipes `|` and redirects `>` `>>`.
- Permissions: `chmod +x`, what `rwx` means, why `sudo` is needed for some commands.
- Processes: `ps`, `Ctrl+C`, exit codes (`echo $?`). Ties to `main()` returning 0 or 1.
- Practice: skipped at Will's request (2026-12-03).

### Block 2: Environment variables and secrets (45 min)
- Shell: `export NAME=value`, `echo $NAME`, `env`, why a variable set in one terminal is not in another.
- Python: `os.environ["NAME"]` vs `os.environ.get("NAME")` (same `[]` vs `.get()` rule as dicts: required vs optional).
- `.env` files: loaded by code or by Docker, never committed. `git check-ignore -v .env`.
- Build: a small `finance_qa/config.py` that reads the API keys from the environment and fails with a clear message naming the missing variable (never printing its value). Used on Day 6.
- If a key ever leaks: revoke it at the provider first, then clean up. Deleting the commit is not enough.

### Block 3: Docker (2.5 hours)
Install (Will runs these; needs his password):
`sudo apt update && sudo apt install docker.io docker-compose-v2 docker-buildx`, then `sudo usermod -aG docker $USER` and restart WSL (`wsl --shutdown` from Windows) so `docker` works without `sudo`. Check with `docker run hello-world`.
Read: Docker "Get started" (https://docs.docker.com/get-started/): what a container is, building an image, running containers, persisting data with volumes and bind mounts, multi-container apps (skim).
Concepts: image vs container, layers and build cache (why `COPY requirements.txt` comes before `COPY . .`), `.dockerignore`, volumes, `--env-file`, why the container should not run as root.
Build:
- `Dockerfile` based on `python:3.14-slim`: install `requirements.txt`, copy the package, default command runs the CLI.
- `.dockerignore`: `.env`, `.venv`, `cache`, `.git`, `data/finance.db`, `__pycache__`. Check the image does not contain `.env`.
- `compose.yaml` with `cache/` and `data/` mounted so downloads are cached between runs (polite fetching) and the database ends up on the host.
- One command for the whole pipeline: rates, pages, build-db, tests. Design decision for Will: a shell script, a `run-all` CLI command, or a Compose service.

### Block 4: Security basics (45 min)
Skim OWASP Top 10 for LLM Applications 2025 (https://genai.owasp.org/llm-top-10/). Focus on LLM01 prompt injection (Day 9), LLM02 sensitive information disclosure, LLM05 improper output handling, LLM09 misinformation (what this project's evals measure), LLM10 unbounded consumption (rate limits and cost, Day 6). Write 3 sentences on which ones apply to this project.

### Block 5: Checkpoint (45 min)
Push, clone the repo from GitHub into a new folder outside the project, and run the one command there. Everything must work with no files copied in by hand except `.env`, and `git log -p` plus the image must contain no secrets. Then review and quiz.

### Day 4 leftovers (optional)
The 5-query SQL checkpoint (about 20 minutes), and tests for `db.py`.
