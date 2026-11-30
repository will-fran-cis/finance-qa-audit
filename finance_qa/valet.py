import time
import json
import csv
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from .web import get_response, FetchError

# Policy rate (target for the overnight rate) and USD/CAD
RATE_SERIES = ["V39079", "FXUSDCAD"]

SERIES_DIR = Path("cache")
RECENT_DAYS = 7  # ranges ending this recently may still be missing data

@dataclass
class Observation: 
    date: str
    value: float

class ValetError(Exception):
    pass


def fetch_observations(series: str, start_date: str, end_date: str) -> list[Observation]: 
    response = load_series(series, start_date, end_date)

    list_observations: list[Observation] = []

    for dictionary in response["observations"]: 
        list_observations.append(Observation(date=dictionary["d"], 
                                             value=float(dictionary[series]["v"])))

    return list_observations


def get_json(url: str, params: dict[str, str]) -> dict:
    """GET a URL and return its JSON as a dict"""
    try: 
        return get_response(url=url, params=params).json()
    except FetchError as fetch_error_list: 
        raise ValetError(f"issue fetching data: {fetch_error_list}")


def load_series(series: str, start_date: str, end_date: str) -> dict:
    """Return the API response, using the cache for ranges that are complete."""
    path = SERIES_DIR / f"{series}_{start_date}_{end_date}.json"
    is_complete = date.fromisoformat(end_date) < date.today() - timedelta(days=RECENT_DAYS)

    if is_complete and path.exists():
        return json.loads(path.read_text(encoding="utf-8"))

    result = get_json(f"https://www.bankofcanada.ca/valet/observations/{series}/json",
                      params={"start_date": start_date, "end_date": end_date})

    # A partial file saved today would look complete next week, so don't save it
    if is_complete:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as dump_file:
            json.dump(result, dump_file, indent=4, ensure_ascii=False)

    return result


def split_by_year(start_date, end_date) -> list[tuple[str, str]]: 
    start_date = date.fromisoformat(start_date)
    end_date = date.fromisoformat(end_date)

    if start_date > end_date:
        raise ValueError(f"start ({start_date}) is after end ({end_date})")

    segments = []
    for year in range(start_date.year, end_date.year + 1):
        seg_start = start_date if year == start_date.year else date(year, 1, 1)
        seg_end = end_date if year == end_date.year else date(year, 12, 31)
        segments.append((seg_start.isoformat(), seg_end.isoformat()))

    return segments


def fetch_history(series, start_date, end_date) -> list[Observation]: 
    history = []
    for chunk_start, chunk_end in split_by_year(start_date, end_date): 
        history.extend(fetch_observations(series, chunk_start, chunk_end))
        time.sleep(0.5)
    return history


def write_rates_csv(histories: dict[str, list[Observation]], path: str) -> None:
    """Write one row per observation, with the series name in the first column."""
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["series", "date", "value"])
        for series, observations in histories.items():
            for observation in observations:
                writer.writerow([series, observation.date, observation.value])
