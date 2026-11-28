import argparse
import sys

from .export import filter_by_topic, write_json
from .loader import ValidationError, load_questions
from .summary import count_by


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="finance_qa", description="Tools for the finance Q&A dataset")
    subparsers = parser.add_subparsers(dest="command", required=True)

    summarize = subparsers.add_parser("summarize", help="count questions by topic and difficulty")
    summarize.add_argument("csv", help="path to the questions CSV")

    export = subparsers.add_parser("export", help="write questions to a JSON file")
    export.add_argument("csv", help="path to the questions CSV")
    export.add_argument("--topic", help="only export this topic (default: all topics)")
    export.add_argument("--out", required=True, help="path of the JSON file to write")

    return parser


def print_counts(title: str, counts: dict[str, int]) -> None:
    print(f"{title}:")
    for key, value in counts.items():
        print(f"  {key}: {value}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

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

    return 0


if __name__ == "__main__":
    sys.exit(main())
