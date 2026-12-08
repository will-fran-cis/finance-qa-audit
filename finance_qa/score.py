"""Score extracted facts against the gold standard, field by field."""
import json
import math
from collections import Counter
from pathlib import Path

from .extract import StructuredResponse, load_gold

OUTCOMES = ["correct", "correct_null", "missed", "wrong", "invented"]


def flatten(facts: dict, prefix: str = "") -> dict[str, object]:
    """{"eligibility": {"min_age": 18}} -> {"eligibility.min_age": 18}"""
    flat: dict[str, object] = {}
    for key, value in facts.items():
        if isinstance(value, dict):
            flat |= flatten(value, f"{prefix}{key}.")
        else:
            flat[f"{prefix}{key}"] = value
    return flat


def classify(gold, predicted) -> str:
    """Compare one field. Return one of OUTCOMES.

    gold and predicted are int, float, bool, str or None.
    """
    # "is None", not "not x": False and 0 are real answers, not missing ones
    if gold is None:
        return "correct_null" if predicted is None else "invented"
    if predicted is None:
        return "missed"
    # bool is a subclass of int, so compare types first: True must not equal 1
    if type(gold) is not type(predicted) and not {type(gold), type(predicted)} <= {int, float}:
        return "wrong"
    if isinstance(gold, float) or isinstance(predicted, float):
        return "correct" if math.isclose(gold, predicted, rel_tol=1e-6) else "wrong"
    return "correct" if gold == predicted else "wrong"


def pick_gold(answers: list[StructuredResponse], account: str) -> StructuredResponse:
    """The gold answer for the account the model chose, or the main answer if none matches."""
    for answer in answers:
        if answer.account == account:
            return answer
    return answers[0]


def score(extractions_path: Path, gold_path: Path) -> list[dict]:
    """Return one row per (provider, url, field) with its outcome."""
    gold = load_gold(gold_path)
    rows: list[dict] = []
    for result in json.loads(extractions_path.read_text(encoding="utf-8")):
        if result["facts"] is None:
            continue  # failed calls and invalid replies are counted separately
        expected = flatten(pick_gold(gold[result["url"]], result["facts"]["account"]).model_dump())
        predicted = flatten(result["facts"])
        for field, gold_value in expected.items():
            rows.append({"provider": result["provider"], "url": result["url"], "field": field,
                         "gold": gold_value, "predicted": predicted[field],
                         "outcome": classify(gold_value, predicted[field])})
    return rows


def print_table(rows: list[dict]) -> None:
    """Accuracy by provider and field, then outcome totals by provider."""
    providers = sorted({row["provider"] for row in rows})
    fields = list(dict.fromkeys(row["field"] for row in rows))

    print(f"{'field':44}" + "".join(f"{p:>12}" for p in providers))
    for field in fields:
        cells = []
        for provider in providers:
            outcomes = [r["outcome"] for r in rows if r["provider"] == provider and r["field"] == field]
            right = sum(o in ("correct", "correct_null") for o in outcomes)
            cells.append(f"{right}/{len(outcomes)}")
        print(f"{field:44}" + "".join(f"{c:>12}" for c in cells))

    print(f"\n{'provider':10}" + "".join(f"{o:>14}" for o in OUTCOMES) + f"{'accuracy':>10}")
    for provider in providers:
        counts = Counter(r["outcome"] for r in rows if r["provider"] == provider)
        total = sum(counts.values())
        accuracy = (counts["correct"] + counts["correct_null"]) / total
        print(f"{provider:10}" + "".join(f"{counts[o]:>14}" for o in OUTCOMES) + f"{accuracy:>10.0%}")
