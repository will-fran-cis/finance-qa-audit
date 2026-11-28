from .loader import REQUIRED
from .models import Question


def count_by(questions: list[Question], field_name: str) -> dict[str, int]:
    """Count how many questions have each value of one field, e.g. "topic"."""
    if field_name not in REQUIRED:
        raise ValueError(f"unknown field: {field_name!r}")

    counts: dict[str, int] = {}
    for question in questions:
        value = getattr(question, field_name)
        counts[value] = counts.get(value, 0) + 1
    return counts
