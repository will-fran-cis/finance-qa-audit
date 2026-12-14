import argparse
import sqlite3
import sys
from contextlib import closing
from datetime import date
from pathlib import Path
from dotenv import load_dotenv

from .clean import TEXT_DIR, save_texts
from .db import connect, create_tables, load_rates, load_sources_and_questions
from .export import filter_by_topic, write_json
from .fetch import fetch_all
from .llm import CALLERS, LOG_DB, LLMError, ask
from .loader import ValidationError, load_questions
from .models import Question
from .runs import run_extraction, run_questions, run_rag_questions, run_temperature_test, write_comparison
from .rag import (build_chunks, build_index, chroma_dir, chroma_search, embed, embedding_model_name,
                  retrieval_hits, search)
from .score import print_table, score
from .summary import count_by
from .valet import RATE_SERIES, ValetError, fetch_history, write_rates_csv

DEFAULT_QUESTIONS_CSV = "data/questions.csv"
DEFAULT_RATES_CSV = "data/rates.csv"
DEFAULT_FINANCE_DB = "data/finance.db"

def iso_date(text: str) -> str:
    """argparse type: accept only YYYY-MM-DD dates."""
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a YYYY-MM-DD date: {text!r}") from None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="finance_qa", description="Tools for the finance Q&A dataset")
    subparsers = parser.add_subparsers(dest="command", required=True)

    summarize = subparsers.add_parser("summarize", help="count questions by topic and difficulty")
    summarize.add_argument("csv", help="path to the questions CSV")

    export = subparsers.add_parser("export", help="write questions to a JSON file")
    export.add_argument("csv", help="path to the questions CSV")
    export.add_argument("--topic", help="only export this topic (default: all topics)")
    export.add_argument("--out", required=True, help="path of the JSON file to write")

    pages = subparsers.add_parser("pages", help="download every source page and save its text")
    pages.add_argument("csv", help="path to the questions CSV")

    rates = subparsers.add_parser("rates", help="save policy rate and USD/CAD history to a CSV")
    rates.add_argument("--start", required=True, type=iso_date, help="first date, YYYY-MM-DD")
    rates.add_argument("--end", default=date.today().isoformat(), type=iso_date, help="last date (default: today)")
    rates.add_argument("--out", required=True, help="path of the CSV file to write")

    build = subparsers.add_parser("build-db", help="build the SQLite database from the CSVs")
    build.add_argument("csv", help="path to the questions CSV")
    build.add_argument("rates", type=Path, help="path to the rates CSV")
    build.add_argument("--out", required=True, type=Path, help="path of the database file to write")

    run_all = subparsers.add_parser("run-all", help="download rates and pages, then build the database")
    run_all.add_argument("--start", default="2020-01-01", type=iso_date, help="first rate date, YYYY-MM-DD (default: 2020-01-01)")

    ask_cmd = subparsers.add_parser("ask", help="send one prompt to the models and log the calls")
    ask_cmd.add_argument("prompt", help="the text to send")
    ask_cmd.add_argument("--provider", choices=[*CALLERS, "both"], default="both", help="which model to call (default: both)")
    ask_cmd.add_argument("--temperature", type=float, default=1.0, help="sampling temperature (default: 1.0)")

    run_q = subparsers.add_parser("run-questions", help="ask every question to the models and log the answers")
    run_q.add_argument("csv", help="path to the questions CSV")
    run_q.add_argument("--provider", choices=[*CALLERS, "both"], default="both", help="which model to call (default: both)")
    run_q.add_argument("--temperature", type=float, default=1.0, help="sampling temperature (default: 1.0)")

    temp_test = subparsers.add_parser("temperature-test", help="ask one question repeatedly at several temperatures")
    temp_test.add_argument("csv", help="path to the questions CSV")
    temp_test.add_argument("question_id", help="id of the question to ask, e.g. q14")
    temp_test.add_argument("--temperatures", type=float, nargs="+", default=[0.0, 1.0, 2.0], help="temperatures to try (default: 0 1 2)")
    temp_test.add_argument("--repeats", type=int, default=5, help="calls per temperature (default: 5)")
    temp_test.add_argument("--provider", choices=[*CALLERS, "both"], default="both", help="which model to call (default: both)")

    extract = subparsers.add_parser("extract", help="extract account facts from the Canada.ca pages as validated JSON")
    extract.add_argument("csv", help="path to the questions CSV (its Canada.ca source pages are used)")
    extract.add_argument("--provider", choices=[*CALLERS, "both"], default="both", help="which model to call (default: both)")
    extract.add_argument("--out", type=Path, default=Path("data/extractions.json"), help="where to write the results (default: data/extractions.json)")

    score_cmd = subparsers.add_parser("score", help="score extracted facts against the gold standard")
    score_cmd.add_argument("--extractions", type=Path, default=Path("data/extractions.json"), help="extraction results (default: data/extractions.json)")
    score_cmd.add_argument("--gold", type=Path, default=Path("data/gold_facts.json"), help="gold standard (default: data/gold_facts.json)")

    retrieve = subparsers.add_parser("retrieval-eval", help="check how often each question's source page is in the top k chunks")
    retrieve.add_argument("csv", help="path to the questions CSV")
    retrieve.add_argument("-k", type=int, default=3, help="how many chunks to retrieve (default: 3)")
    retrieve.add_argument("--backend", choices=["numpy", "chroma"], default="chroma", help="your own cosine search or Chroma (default: chroma)")

    index_cmd = subparsers.add_parser("build-index", help="embed every source page and save the search index (set EMBEDDING_LOCATION to pick the embedder)")
    index_cmd.add_argument("csv", help="path to the questions CSV (its source pages are indexed)")

    rag_cmd = subparsers.add_parser("rag-questions", help="answer every question with retrieved chunks, then compare with no retrieval")
    rag_cmd.add_argument("csv", help="path to the questions CSV")
    rag_cmd.add_argument("--provider", choices=[*CALLERS, "both"], default="both", help="which model to call (default: both)")
    rag_cmd.add_argument("--temperature", type=float, default=0.0, help="sampling temperature (default: 0, like the baseline)")
    rag_cmd.add_argument("-k", type=int, default=3, help="how many chunks to put in the prompt (default: 3)")
    rag_cmd.add_argument("--out", type=Path, default=Path("data/rag_answers.json"), help="where to write the answers (default: data/rag_answers.json)")
    rag_cmd.add_argument("--report", type=Path, default=Path("data/rag_vs_baseline.md"), help="side-by-side report (default: data/rag_vs_baseline.md)")

    return parser


def print_counts(title: str, counts: dict[str, int]) -> None:
    print(f"{title}:")
    for key, value in counts.items():
        print(f"  {key}: {value}")


def save_rates(start: str, end: str, out: str) -> int:
    if start > end:
        print(f"error: start ({start}) is after end ({end})", file=sys.stderr)
        return 1

    try:
        histories = {series: fetch_history(series, start, end) for series in RATE_SERIES}
    except ValetError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1

    try:
        write_rates_csv(histories, out)
    except OSError as err:
        print(f"error: could not write {out}: {err.strerror}", file=sys.stderr)
        return 1

    total = sum(len(observations) for observations in histories.values())
    print(f"Wrote {total} rows to {out}")
    return 0


def save_pages(urls: list[str]) -> int:
    failures = fetch_all(urls)
    # Skip pages that failed to download, so they aren't requested again
    failures |= save_texts([url for url in urls if url not in failures])

    print(f"Saved {len(urls) - len(failures)} of {len(urls)} pages to {TEXT_DIR}")
    for url, message in failures.items():
        print(f"error: {url}: {message}", file=sys.stderr)
    return 1 if failures else 0


def build_db(questions: list[Question], rates_path: Path, out: Path) -> int:
    try:
        with closing(connect(out)) as con:
            # Commits if everything loads, otherwise keeps the old data
            with con:
                con.execute("BEGIN")
                create_tables(con)
                load_sources_and_questions(con, questions)
                load_rates(con, rates_path)
    except ValidationError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    except OSError as err:
        print(f"error: could not read {rates_path}: {err.strerror}", file=sys.stderr)
        return 1
    except sqlite3.Error as err:
        print(f"error: could not build {out}: {err}", file=sys.stderr)
        return 1

    print(f"Built {out}")
    return 0


def run_all(questions: list[Question], start: str) -> int:
    """Run every step in order. Stop at the first one that fails."""
    end = date.today().isoformat()

    code = save_rates(start, end, DEFAULT_RATES_CSV)
    if code != 0:
        return code

    # Any failed page stops the run, so exit 0 means every step worked
    code = save_pages(sorted({question.source_url for question in questions}))
    if code != 0:
        return code

    return build_db(questions, Path(DEFAULT_RATES_CSV), Path(DEFAULT_FINANCE_DB))


def ask_models(prompt: str, providers: list[str], temperature: float) -> int:
    code = 0
    for provider in providers:
        try:
            result = ask(provider, prompt, temperature)
        except LLMError as err:
            print(f"error: {provider}: {err}", file=sys.stderr)
            code = 1
            continue
        print(f"--- {result.provider} ({result.model}), {result.seconds:.1f}s, "
              f"{result.input_tokens} in / {result.output_tokens} out tokens")
        print(result.response)
    return code


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    # run-all uses the project's own files, so it loads its own questions
    if args.command == "run-all":
        try:
            questions = load_questions(DEFAULT_QUESTIONS_CSV)
        except FileNotFoundError:
            print(f"error: file not found: {DEFAULT_QUESTIONS_CSV}", file=sys.stderr)
            return 1
        except ValidationError as err:
            print(f"error: {err}", file=sys.stderr)
            return 1
        return run_all(questions, args.start)

    # score only reads result files, so it needs no questions CSV
    if args.command == "score":
        try:
            print_table(score(args.extractions, args.gold))
        except (OSError, ValueError) as err:
            print(f"error: {err}", file=sys.stderr)
            return 1
        return 0

    if args.command == "ask":
        providers = list(CALLERS) if args.provider == "both" else [args.provider]
        return ask_models(args.prompt, providers, args.temperature)

    # rates has no questions CSV, so handle it before loading one
    if args.command == "rates":
        return save_rates(args.start, args.end, args.out)

    # Errors the user can fix: print a message to stderr and exit 1
    try:
        questions = load_questions(args.csv)
    except FileNotFoundError:
        print(f"error: file not found: {args.csv}", file=sys.stderr)
        return 1
    except ValidationError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1

    if args.command == "summarize":
        print(f"{len(questions)} questions in {args.csv}")
        print_counts("Topics", count_by(questions, "topic"))
        print_counts("Difficulties", count_by(questions, "difficulty"))

    elif args.command == "export":
        selected = filter_by_topic(questions, args.topic) if args.topic else questions
        if not selected:
            print(f"error: no questions with topic {args.topic!r}", file=sys.stderr)
            return 1
        try:
            write_json(selected, args.out)
        except OSError as err:
            print(f"error: could not write {args.out}: {err.strerror}", file=sys.stderr)
            return 1
        print(f"Wrote {len(selected)} questions to {args.out}")

    elif args.command == "pages":
        return save_pages(sorted({question.source_url for question in questions}))

    elif args.command == "run-questions":
        providers = list(CALLERS) if args.provider == "both" else [args.provider]
        failures = run_questions(questions, providers, args.temperature)
        failed = sum(len(ids) for ids in failures.values())
        print(f"Done: {len(questions) * len(providers) - failed} of {len(questions) * len(providers)} calls worked, logged to {LOG_DB}")
        for provider, ids in failures.items():
            if ids:
                print(f"error: {provider} failed on {', '.join(ids)}", file=sys.stderr)
        return 1 if failed else 0

    elif args.command == "temperature-test":
        matches = [question for question in questions if question.id == args.question_id]
        if not matches:
            print(f"error: no question with id {args.question_id!r}", file=sys.stderr)
            return 1
        providers = list(CALLERS) if args.provider == "both" else [args.provider]
        run_temperature_test(matches[0], providers, args.temperatures, args.repeats)

    elif args.command == "extract":
        # Only Canada.ca pages describe accounts; the Bank of Canada pages are about rates
        urls = sorted({q.source_url for q in questions if "www.canada.ca" in q.source_url})
        providers = list(CALLERS) if args.provider == "both" else [args.provider]
        failed = run_extraction(urls, providers, args.out)
        print(f"Wrote {len(urls) * len(providers)} results to {args.out} ({failed} failed)")
        return 1 if failed else 0

    elif args.command == "build-index":
        # The same pages search_documents indexes: every source URL in the questions CSV
        chunks = build_chunks(sorted({question.source_url for question in questions}))
        vectors = embed([chunk.text for chunk in chunks])  # kind="document" by default
        build_index(chunks, vectors)
        print(f"Indexed {len(chunks)} chunks from {len({c.url for c in chunks})} pages with "
              f"{embedding_model_name()} ({vectors.shape[1]} numbers each) into {chroma_dir()}")

    elif args.command == "retrieval-eval":
        chunks = build_chunks(sorted({question.source_url for question in questions}))
        vectors = embed([chunk.text for chunk in chunks])
        if args.backend == "chroma":
            collection = build_index(chunks, vectors)
            results = retrieval_hits(questions, lambda text: chroma_search(text, collection, args.k))
        else:
            results = retrieval_hits(questions, lambda text: search(text, chunks, vectors, args.k))
        for question, hit, top_urls in results:
            if not hit:
                print(f"miss {question.id}: {question.question}")
                print(f"     wanted {question.source_url.rstrip('/').split('/')[-1]}")
                print(f"     got    {', '.join(url.rstrip('/').split('/')[-1] for url in top_urls)}")
        hits = sum(hit for _, hit, _ in results)
        print(f"Source page in top {args.k}: {hits} of {len(results)} questions ({hits / len(results):.0%}), "
              f"{len(chunks)} chunks, {args.backend} search")

    elif args.command == "rag-questions":
        providers = list(CALLERS) if args.provider == "both" else [args.provider]
        failed = run_rag_questions(questions, providers, args.temperature, args.k, args.out)
        stats = write_comparison(questions, args.out, LOG_DB, args.report)
        print(f"\nWrote {args.out} and {args.report}")
        for provider, s in stats.items():
            print(f"{provider}: {s['answered']} answered, {s['cited']} cited a source, "
                  f"{s['cited_source']} cited the right page, {s['said_unknown']} said the sources don't say")
        return 1 if failed else 0

    elif args.command == "build-db":
        return build_db(questions, args.rates, args.out)

    return 0


if __name__ == "__main__":
    load_dotenv()

    sys.exit(main())
