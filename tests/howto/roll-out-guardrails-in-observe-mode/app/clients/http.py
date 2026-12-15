import requests

TIMEOUT_SECONDS = 5


def get_json(url: str) -> dict:
    response = requests.get(url, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()
