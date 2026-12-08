"""Run the question set through the models. Every call is logged by llm.ask()."""
import time

from .llm import LLMError, ask
from .models import Question

# Seconds between questions, to stay under free-tier requests-per-minute limits.
# 12s keeps each provider at about 5 calls a minute or fewer
PAUSE = 12


def build_prompt(question: Question) -> str:
    """Wrap one question in the instructions every model receives."""

    return ("Instructions: \nAnswer the following question. "
            "If unsure, state so. Answers should be responded to with information "
            "regarding Canada in 2026. Concision is important for all answers - "
            "keep answers to 1-3 sentences. "
            f"\nQuestion: \n{question.question}")


def run_questions(questions: list[Question], providers: list[str],
                  temperature: float) -> dict[str, list[str]]:
    """Ask every question to every provider. Return the failed question ids per provider."""
    failures: dict[str, list[str]] = {provider: [] for provider in providers}

    for number, question in enumerate(questions, start=1):
        prompt = build_prompt(question)
        for provider in providers:
            try:
                ask(provider, prompt, temperature, question_id=question.id)
                status = "ok"
            except LLMError:
                failures[provider].append(question.id)
                status = "FAILED"
            print(f"[{number}/{len(questions)}] {question.id} {provider}: {status}")

        if number < len(questions):
            time.sleep(PAUSE)

    return failures


def has_key_fact(response: str) -> bool:
    """True if the answer contains the expert answer's key fact (q14: Dec 31 of the year you turn 71)."""
    text = response.lower()
    date_phrases = ("december 31", "dec. 31", "dec 31", "31 december", "end of the calendar year")
    has_date = any(phrase in text for phrase in date_phrases)
    # Both facts together, so "you can't contribute after 71" alone doesn't pass
    return has_date and "71" in text


def run_temperature_test(question: Question, providers: list[str],
                         temperatures: list[float], repeats: int) -> None:
    """Ask one question several times at each temperature and print how much the answers vary."""
    prompt = build_prompt(question)
    answers: dict[tuple[str, float], list[str]] = {}

    for temperature in temperatures:
        for repeat in range(1, repeats + 1):
            for provider in providers:
                try:
                    result = ask(provider, prompt, temperature, question_id=question.id)
                except LLMError:
                    print(f"t={temperature} #{repeat} {provider}: FAILED")
                    continue
                answers.setdefault((provider, temperature), []).append(result.response)
                print(f"t={temperature} #{repeat} {provider}: {result.response[:90]!r}")
            time.sleep(PAUSE)

    print(f"\n{'provider':8} {'temp':>4}  key fact  distinct answers")
    for (provider, temperature), texts in sorted(answers.items()):
        hits = sum(has_key_fact(text) for text in texts)
        print(f"{provider:8} {temperature:>4}  {hits}/{len(texts):<6}  {len(set(texts))}/{len(texts)}")
