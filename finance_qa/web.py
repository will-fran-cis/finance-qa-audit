import requests
import time

class FetchError(Exception): 
    pass

MAX_ATTEMPTS = 4
TIMEOUT = 10

def get_response(url: str, 
                 params: dict[str, str] | None = None, 
                 headers: dict[str, str] | None = None) -> requests.Response: 

    problem_log: list[str] = []

    for attempt in range(MAX_ATTEMPTS):
        try:
            response = requests.get(url,
                                    params=params, timeout=TIMEOUT, 
                                    headers=headers)

        except (requests.Timeout, requests.ConnectionError) as err:
            problem_log.append(f"attempt {attempt + 1}: {err}")

        else:
            status = response.status_code
            if status == 200:
                return response

            problem = f"attempt {attempt + 1}: HTTP {status}"
            # Anything except 429 and 5xx is permanent, so retrying won't help
            if status != 429 and status < 500:
                raise FetchError(f"{url} failed: {problem}")
            problem_log.append(problem)

        # Wait 1s, 2s, 4s between attempts, but not after the last one
        if attempt < MAX_ATTEMPTS - 1:
            time.sleep(2 ** attempt)
    
    raise FetchError(f"{url} failed after {MAX_ATTEMPTS} attempts:\n" + "\n".join(problem_log))