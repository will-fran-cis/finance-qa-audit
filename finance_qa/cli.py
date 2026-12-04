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
from .loader import ValidationError, load_questions
from .models import Question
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

    elif args.command == "build-db":
        return build_db(questions, args.rates, args.out)

    return 0


if __name__ == "__main__":
    load_dotenv()

    sys.exit(main())
