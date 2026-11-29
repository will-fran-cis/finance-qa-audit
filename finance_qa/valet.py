import requests
import time
from dataclasses import dataclass

MAX_ATTEMPTS = 4
TIMEOUT = 10

@dataclass
class Observation: 
    date: str
    value: float

class ValetError(Exception):
    pass


def fetch_observations(series: str, start_date: str, end_date: str) -> list[Observation]: 
    params = {"start_date": start_date, "end_date": end_date}

    response = get_json(f"https://www.bankofcanada.ca/valet/observations/{series}/json", 
                        params=params)

    list_observations = []

    for dictionary in response["observations"]: 
        list_observations.append(Observation(date=dictionary["d"], 
                                             value=float(dictionary[series]["v"])))

    return list_observations


def get_json(url: str, params: dict[str, str]) -> dict:
    """GET a URL and return its JSON, retrying temporary failures."""
    problem_log: list[str] = []

    for attempt in range(MAX_ATTEMPTS):
        try:
            response = requests.get(url,
                                    params=params, timeout=TIMEOUT)

        except (requests.Timeout, requests.ConnectionError) as err:
            problem_log.append(f"attempt {attempt + 1}: {err}")

        else:
            status = response.status_code
            if status == 200:
                return response.json()

            problem = f"attempt {attempt + 1}: HTTP {status}"
            # Anything except 429 and 5xx is permanent, so retrying won't help
            if status != 429 and status < 500:
                raise ValetError(f"{url} failed: {problem}")
            problem_log.append(problem)

        # Wait 1s, 2s, 4s between attempts, but not after the last one
        if attempt < MAX_ATTEMPTS - 1:
            time.sleep(2 ** attempt)

    raise ValetError(f"{url} failed after {MAX_ATTEMPTS} attempts:\n" + "\n".join(problem_log))
