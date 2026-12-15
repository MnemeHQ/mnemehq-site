import requests
from requests.adapters import HTTPAdapter, Retry

TIMEOUT_SECONDS = 5

_session = requests.Session()
_session.mount("https://", HTTPAdapter(max_retries=Retry(total=3, backoff_factor=0.5)))


def get_json(url: str) -> dict:
    response = _session.get(url, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()
