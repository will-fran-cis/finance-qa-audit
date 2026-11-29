import json
from pathlib import Path

import pytest

from finance_qa.cli import main
from finance_qa.loader import ValidationError, load_questions

DATA = Path(__file__).parent / "data"


# Loader: a valid file loads every question
def test_valid_file_loads_all_questions():
    assert len(load_questions(DATA / "valid.csv")) == 4


# Loader: each kind of bad row raises ValidationError naming the row
def test_missing_field_raises():
    with pytest.raises(ValidationError, match="row 3: missing field: answer"):
        load_questions(DATA / "blank_field.csv")


def test_invalid_topic_raises():
    with pytest.raises(ValidationError, match="row 3: bad topic: 'TSFA'"):
        load_questions(DATA / "bad_topic.csv")


def test_duplicate_id_raises():
    with pytest.raises(ValidationError, match="row 4: duplicate id: q01"):
        load_questions(DATA / "duplicate_id.csv")


# CLI: export with --topic writes only that topic
def test_export_with_topic_writes_only_that_topic(tmp_path):
    out = tmp_path / "out.json"

    exit_code = main(["export", str(DATA / "valid.csv"), "--topic", "TFSA", "--out", str(out)])

    assert exit_code == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert len(data) == 2
    assert all(question["topic"] == "TFSA" for question in data)


# CLI: a bad file prints a clean error and exits 1 (no traceback)
def test_cli_reports_validation_error(capsys):
    exit_code = main(["summarize", str(DATA / "bad_topic.csv")])

    assert exit_code == 1
    assert "bad topic" in capsys.readouterr().err
