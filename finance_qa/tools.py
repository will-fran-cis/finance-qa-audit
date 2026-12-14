"""The tools the agent can call. Each takes plain arguments and returns a dict.

Tool results go back to the model as text, so problems are returned as
{"error": "..."} instead of raised: the model can read the error and try
again (a different date, a fixed expression) instead of the run crashing.
"""
import ast
import csv
import json
import operator
import sqlite3
from contextlib import closing
from pathlib import Path
from datetime import date as d

FINANCE_DB = Path("data") / "finance.db"
# A long weekend leaves up to 4 days without a rate; more than a week means the data has a real gap
STALE_DAYS = 7

# The only operations calculate() will perform, mapped to the functions that do them
BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,  # for compound interest, e.g. 1.025 ** 5
}
UNARY_OPERATORS = {ast.USub: operator.neg, ast.UAdd: operator.pos}
MAX_EXPONENT = 100
# No personal-finance number is this big; capping every step stops (10**100)**100 style blow-ups
MAX_VALUE = 10**15
MAX_EXPRESSION_LENGTH = 200

# What each series id means, so the model can pick the right one
RATE_SERIES = {
    "V39079": "Bank of Canada policy interest rate (target for the overnight rate), percent",
    "FXUSDCAD": "USD/CAD exchange rate: Canadian dollars for 1 US dollar",
}


def get_rate(series: str, date: str, db: Path = FINANCE_DB) -> dict:
    """The value of a rate series on a date (YYYY-MM-DD).

    Returns {"series": ..., "date": ..., "value": ...} or {"error": "..."}.
    """

    initial_errors: list[str] = []

    # Check to make sure series is operable (the model may send any type)
    if not isinstance(series, str) or series not in RATE_SERIES:
        initial_errors.append(f"{series!r} is not a valid series. Use one of: {', '.join(RATE_SERIES)}.")

    # Check to make sure date is operable
    try:
        clean_date = d.fromisoformat(date)
    except (TypeError, ValueError):
        initial_errors.append(f"{date!r} is not a valid date. Use YYYY-MM-DD, e.g. 2026-10-28")

    # One dict, whatever went wrong, so every tool result has the same shape
    if initial_errors:
        return {"error": " ".join(initial_errors)}

    # Most recent value on or before the date: weekends and holidays have no row
    with closing(sqlite3.connect(db)) as conn:
        row = conn.execute(
            "SELECT series, date, value FROM rates WHERE series = ? AND date <= ? ORDER BY date DESC LIMIT 1",
            (series, clean_date.isoformat())).fetchone()

    if row is None:
        return {"error": f"No {series} data on or before {clean_date.isoformat()}. The data starts in 2020."}

    found_series, found_date, value = row
    answer_dict = {"series": found_series, "date": found_date, "value": value}

    # Say so when the closest value is far from the date asked, e.g. a future date
    gap = (clean_date - d.fromisoformat(found_date)).days
    if gap > STALE_DAYS:
        answer_dict["note"] = (f"No data for {clean_date.isoformat()}; this is the latest value before it, "
                               f"{gap} days earlier.")

    return answer_dict


def calculate(expression: str) -> dict:
    """Evaluate arithmetic like "7000 * 5 + 6500" or "(2.5 - 2.25) * 100".

    Returns {"expression": ..., "result": ...} or {"error": "..."}.
    Must never run code: the expression comes from a model that may have read injected text.
    The expression is parsed into a tree and computed here, node by node; eval() is never used.
    """
    if not isinstance(expression, str) or not expression.strip():
        return {"error": "Send the arithmetic as text, e.g. \"7000 * 5\"."}
    if len(expression) > MAX_EXPRESSION_LENGTH:
        return {"error": f"Expression too long (over {MAX_EXPRESSION_LENGTH} characters)."}

    try:
        tree = ast.parse(expression, mode="eval")  # "eval" mode: one expression, not statements
        result = _compute(tree.body)
    except SyntaxError:
        return {"error": f"{expression!r} is not valid arithmetic. Use numbers, + - * / ** and brackets."}
    except ZeroDivisionError:
        return {"error": "Division by zero."}
    except (OverflowError, RecursionError):
        return {"error": "The result is too large to compute."}
    except ValueError as err:  # raised by _compute for anything that isn't arithmetic
        return {"error": str(err)}

    # Hide float noise like 0.30000000000000004, keep whole numbers as ints
    if isinstance(result, float):
        result = round(result, 10)
        if result.is_integer():
            result = int(result)
    return {"expression": expression, "result": result}


def _compute(node: ast.AST) -> int | float:
    """Compute one node of the expression tree. Only numbers and arithmetic are allowed."""
    # A number. bool is a subclass of int, so True/False are rejected explicitly
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value

    # -5 or +5
    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPERATORS:
        return UNARY_OPERATORS[type(node.op)](_compute(node.operand))

    # left <operator> right: compute both sides first, then combine
    if isinstance(node, ast.BinOp) and type(node.op) in BINARY_OPERATORS:
        left, right = _compute(node.left), _compute(node.right)
        # A huge exponent (9 ** 9 ** 9) would freeze the machine, so cap it
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise ValueError(f"Exponent too large (over {MAX_EXPONENT}).")
        value = BINARY_OPERATORS[type(node.op)](left, right)
        if abs(value) > MAX_VALUE:
            raise ValueError(f"Result too large (over {MAX_VALUE:,}).")
        return value

    # Anything else: names, function calls, attributes, strings, lists...
    raise ValueError(f"Not allowed in a calculation: {type(node).__name__}. Use only numbers and + - * / **.")


QUESTIONS_CSV = Path("data") / "questions.csv"
SEARCH_RESULTS = 3
_collection = None  # the Chroma index, built on the first search


def search_documents(query: str) -> dict:
    """The chunks of the cached Canada.ca and Bank of Canada pages most similar to the query.

    Returns {"results": [{"source": 1, "url": ..., "text": ...}, ...]} or {"error": "..."}.
    """
    # Imported here: rag pulls in Chroma (and PyTorch in local mode), slow to load
    from .rag import EmbeddingError, build_chunks, build_index, chroma_search, embed, embedding_backend, load_index

    if not isinstance(query, str) or not query.strip():
        return {"error": "Send a search query as text, e.g. \"TFSA dollar limit 2026\"."}

    global _collection
    if _collection is None:
        try:
            _collection = load_index()  # the index saved by build-index
        except EmbeddingError as err:
            if embedding_backend() != "local":
                # A Gemini rebuild costs 141 API calls and needs the page text, which a
                # deployed server doesn't have: build it beforehand instead
                return {"error": f"Search is unavailable: {err}"}
            # Locally the model is free, so build (and save) the index on first use
            with open(QUESTIONS_CSV, newline="", encoding="utf-8") as f:
                urls = sorted({row["source_url"] for row in csv.DictReader(f)})
            chunks = build_chunks(urls)
            _collection = build_index(chunks, embed([chunk.text for chunk in chunks]))

    found = chroma_search(query, _collection, SEARCH_RESULTS)
    return {"results": [{"source": n, "url": chunk.url, "text": chunk.text}
                        for n, (_, chunk) in enumerate(found, start=1)]}


# What the model sees: one JSON schema per tool (Groq / OpenAI format).
# The descriptions decide when the model picks each tool, so they are part of the prompt.
TOOLS = [
    {"type": "function", "function": {
        "name": "search_documents",
        "description": "Search official Canada.ca pages (TFSA, RRSP, FHSA rules and limits) and Bank of "
                       "Canada pages (policy rate decisions). Returns the 3 most relevant passages with "
                       "their URLs. Use it for any rule, limit, age or deadline. CRA pages call yearly "
                       "maximums 'dollar limits': for a limit in a given year, search e.g. "
                       "'TFSA dollar limit 2022'.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string", "description": "What to look for, e.g. 'FHSA lifetime limit'"}},
            "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "get_rate",
        "description": "Look up a Bank of Canada rate on a date (2020 onwards). Returns the most recent "
                       "value on or before that date, and the date it is from.",
        "parameters": {"type": "object", "properties": {
            "series": {"type": "string", "enum": list(RATE_SERIES),
                       "description": "; ".join(f"{k}: {v}" for k, v in RATE_SERIES.items())},
            "date": {"type": "string", "description": "YYYY-MM-DD"}},
            "required": ["series", "date"]}}},
    {"type": "function", "function": {
        "name": "calculate",
        "description": "Do arithmetic exactly. Supports numbers, + - * / ** and brackets. Use it for every "
                       "sum or product instead of calculating in your head.",
        "parameters": {"type": "object", "properties": {
            "expression": {"type": "string", "description": "e.g. '6000 + 6500 + 7000'"}},
            "required": ["expression"]}}},
]

TOOL_FUNCTIONS = {"search_documents": search_documents, "get_rate": get_rate, "calculate": calculate}
TOOL_SCHEMAS = {tool["function"]["name"]: tool["function"] for tool in TOOLS}


def run_tool(name: str, arguments: str) -> dict:
    """Run one tool call from the model. arguments is the JSON text the model wrote.

    Never raises: unknown tools, bad JSON and wrong arguments all become {"error": "..."}.
    """
    if name not in TOOL_FUNCTIONS:
        return {"error": f"Unknown tool {name!r}. Available: {', '.join(TOOL_FUNCTIONS)}."}
    try:
        kwargs = json.loads(arguments or "{}")
    except json.JSONDecodeError:
        return {"error": f"Arguments for {name} are not valid JSON: {arguments!r}"}
    if not isinstance(kwargs, dict):
        return {"error": f"Arguments for {name} must be a JSON object."}
    # Only the arguments the schema offers: get_rate also has a db parameter,
    # and a model (or an injected page) must not be able to point it at another file
    allowed = set(TOOL_SCHEMAS[name]["parameters"]["properties"])
    extra = set(kwargs) - allowed
    if extra:
        return {"error": f"Unexpected arguments for {name}: {', '.join(sorted(extra))}. "
                         f"Allowed: {', '.join(sorted(allowed))}."}
    try:
        return TOOL_FUNCTIONS[name](**kwargs)
    except TypeError as err:  # missing or unexpected argument names
        return {"error": f"Wrong arguments for {name}: {err}"}
