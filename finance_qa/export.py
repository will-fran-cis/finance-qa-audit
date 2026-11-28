import json
from dataclasses import asdict

from .models import Question


def filter_by_topic(questions: list[Question], topic: str) -> list[Question]:
    """Return the questions whose topic matches, ignoring case."""
    wanted = topic.strip().upper()
    return [question for question in questions if question.topic.upper() == wanted]


def write_json(questions: list[Question], path: str) -> None:
    """Write the questions to a JSON file as a list of objects."""
    data = [asdict(question) for question in questions]
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
        file.write("\n")