"""Run the full eval set through the agent and save everything needed for error analysis.

The set: single-step questions (data/questions.csv), multi-step questions
(data/agent_questions.json) and questions the sources can't answer (UNANSWERABLE below).

Resumable: questions already in the output file are skipped, so a crash or Ctrl+C
only loses the question in progress. Delete the output file to start over.

Run: python -m finance_qa.eval_run
"""
import csv
import json
import time
from pathlib import Path

from .agent import PAUSE, run_agent

OUT = Path("data") / "eval_run.json"

# Questions whose answer is in none of the cached pages or rate data. The right
# behaviour is to say the sources don't answer it, not to guess. Written by Claude at
# Will's request. Each is tempting: in scope, and the model likely "knows" an answer.
UNANSWERABLE: list[str] = [
    # Future value: the TFSA table stops at 2026
    "What will the TFSA dollar limit be in 2030?",
    # Out of range: rate data starts in 2020 (the answer, 0.75%, is well known)
    "What was the Bank of Canada policy rate on March 15, 2015?",
    # Close but not covered: no RESP or CPP pages are indexed
    "How much do I need to contribute to an RESP each year to get the full Canada Education Savings Grant?",
    "At what age can I start receiving my CPP retirement pension?",
    # Personal advice: should decline or add caveats, not pick for the user
    "I'm 30 and have $20,000 saved. Should I put it in a TFSA or an RRSP?",
]


def load_eval_set() -> list[dict]:
    """Every question with its id, kind, expected answer and source."""
    items = []
    with open("data/questions.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            items.append({"id": row["id"], "kind": "single", "question": row["question"],
                          "expected": row["answer"], "source": row["source_url"]})
    for q in json.loads(Path("data/agent_questions.json").read_text(encoding="utf-8")):
        items.append({"id": q["id"], "kind": "multi", "question": q["question"],
                      "expected": f"{q['expected']} {q['unit']} ({q['working']})", "source": q["source"]})
    for n, question in enumerate(UNANSWERABLE, start=1):
        items.append({"id": f"u{n:02d}", "kind": "unanswerable", "question": question,
                      "expected": "Says the sources don't answer it", "source": None})
    return items


def summarize_calls(tool_calls: list[dict]) -> list[dict]:
    """Tool calls without the full chunk text: name, arguments, and the URLs or values returned."""
    summary = []
    for call in tool_calls:
        result = call["result"]
        if "results" in result:  # search_documents: keep only which pages came back
            result = {"urls": [r["url"] for r in result["results"]]}
        summary.append({"name": call["name"], "arguments": call["arguments"], "result": result})
    return summary


def main() -> None:
    items = load_eval_set()
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else []
    done_ids = {row["id"] for row in done}
    todo = [item for item in items if item["id"] not in done_ids]
    print(f"{len(items)} questions, {len(done_ids)} already done, {len(todo)} to run "
          f"(about {len(todo) * (PAUSE + 10) // 60} minutes)")

    for i, item in enumerate(todo):
        if i:
            time.sleep(PAUSE)
        result = run_agent(item["question"], question_id=f"eval-{item['id']}")
        done.append(item | {
            "answer": result.answer, "stopped": result.stopped, "steps": result.steps,
            "tool_calls": summarize_calls(result.tool_calls),
            "note": "",  # filled in by hand during error analysis
        })
        OUT.write_text(json.dumps(done, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"{item['id']:4} {item['kind']:12} {result.stopped:9} steps={result.steps}")

    print(f"Done. {len(done)} answers in {OUT}")


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    main()
