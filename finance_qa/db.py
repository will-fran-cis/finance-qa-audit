import sqlite3
import csv
from pathlib import Path
from urllib.parse import urlsplit
from .loader import ValidationError
from .models import Question



def connect(path: Path) -> sqlite3.Connection:
    """Open the database with foreign keys enforced."""
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def create_tables(con: sqlite3.Connection) -> None:
    """Drop and recreate every table, leaving them empty."""
    # questions points at sources, so it is dropped first
    con.execute("DROP TABLE IF EXISTS questions")
    con.execute("DROP TABLE IF EXISTS sources")
    con.execute("DROP TABLE IF EXISTS rates")

    con.execute("""
        CREATE TABLE sources (
            id   INTEGER PRIMARY KEY,
            url  TEXT NOT NULL UNIQUE,
            site TEXT NOT NULL
        )
    """)
    con.execute("""
        CREATE TABLE questions (
            id         TEXT NOT NULL PRIMARY KEY,
            question   TEXT NOT NULL,
            topic      TEXT NOT NULL,
            answer     TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            source_id  INTEGER NOT NULL REFERENCES sources(id)
        )
    """)
    con.execute("""
        CREATE TABLE rates (
            series TEXT NOT NULL,
            date   TEXT NOT NULL,
            value  REAL NOT NULL,
            PRIMARY KEY (series, date)
        )
    """)


def load_sources_and_questions(con: sqlite3.Connection, questions: list[Question]) -> None:

    source_ids = {}

    for question in questions:

        # If the url is already in ids, don't add it
        if question.source_url in source_ids:
            continue

        cur = con.execute(
            """
            INSERT INTO sources (url, site)
            VALUES (?, ?)
            """,
            (question.source_url, urlsplit(question.source_url).netloc)
        )

        source_ids[question.source_url] = cur.lastrowid

    for question in questions:

        con.execute(
            """
            INSERT INTO questions (id, question, topic, answer, difficulty, source_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                question.id,
                question.question,
                question.topic,
                question.answer,
                question.difficulty,
                source_ids[question.source_url],
            ),
        )


def load_rates(con: sqlite3.Connection, path: Path) -> None:
    """Insert every row of the rates CSV. Raise ValidationError on a bad row."""
    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for i, row in enumerate(reader, start=2):
            try:
                values = (row["series"], row["date"], float(row["value"]))
            except KeyError as err:
                raise ValidationError(f"{path}: missing column: {err}") from None
            except (TypeError, ValueError):
                # float(None) is a TypeError: the row is too short
                raise ValidationError(f"{path} row {i}: bad value: {row['value']!r}") from None

            con.execute("INSERT INTO rates (series, date, value) VALUES (?, ?, ?)", values)
