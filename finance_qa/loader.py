import csv
from dataclasses import fields

from .models import Question

# Allowed values, and the required columns (taken from the Question dataclass
# so the field list lives in one place)
TOPICS = {"TFSA", "RRSP", "FHSA", "RATES"}
DIFFICULTIES = {"easy", "medium", "hard"}
REQUIRED = [field.name for field in fields(Question)]


class ValidationError(Exception):
    pass


def load_questions(path: str) -> list[Question]:
    """Load and validate every row. Raise one ValidationError listing all problems."""
    file_errors: list[str] = []
    unique_ids: set[str] = set()
    question_list: list[Question] = []

    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        # Fail fast on the header: a missing column would otherwise be
        # reported once per row
        if reader.fieldnames is None:
            raise ValidationError(f"{path} is empty")
        missing = [name for name in REQUIRED if name not in reader.fieldnames]
        if missing:
            raise ValidationError(f"header row missing: {', '.join(missing)}")

        # Collect every problem in every row, then report them together
        for i, row in enumerate(reader, start=2):
            row_errors = check_row(row)

            row_id = (row.get("id") or "").strip()
            if row_id and row_id in unique_ids:
                row_errors.append(f"duplicate id: {row_id}")
            unique_ids.add(row_id)

            file_errors.extend(f"row {i}: {error}" for error in row_errors)

            if not row_errors:
                question_list.append(Question(**{name: row[name] for name in REQUIRED}))

    if file_errors:
        message = f"{len(file_errors)} problems in {path}:\n" + "\n".join(file_errors)
        raise ValidationError(message)
    
    return question_list


def check_row(row: dict[str, str]) -> list[str]:
    """Return a list of problems with one row (empty if the row is valid)."""
    errors: list[str] = []

    # Missing (None, for a row with too few values) or blank counts as missing
    for key in REQUIRED:
        if not (row.get(key) or "").strip():
            errors.append(f"missing field: {key}")

    # DictReader stores extra values under the key None
    if None in row:
        errors.append("too many values")

    # Only check values that are present, so a blank field isn't reported twice
    topic = row.get("topic") or ""
    if topic and topic not in TOPICS:
        errors.append(f"bad topic: {topic!r}")

    difficulty = row.get("difficulty") or ""
    if difficulty and difficulty not in DIFFICULTIES:
        errors.append(f"bad difficulty: {difficulty!r}")

    url = row.get("source_url") or ""
    if url and not url.startswith("https://"):
        errors.append(f"source_url must use https: {url!r}")

    return errors
