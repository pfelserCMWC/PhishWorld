import time

import requests

from . import config

BASE_URL = "https://api.phish.net/v5"


class PhishApiError(RuntimeError):
    pass


class PhishApiClient:
    def __init__(self, api_key: str | None = None, session: requests.Session | None = None):
        self.api_key = api_key or config.PHISH_API_KEY
        if not self.api_key:
            raise PhishApiError(
                "No PHISH_API_KEY found. Set it in a .env file or the environment "
                "(get a free key at https://phish.net/api/keys)."
            )
        self.session = session or requests.Session()

    def get(self, path: str, params: dict | None = None, max_retries: int = 5) -> list:
        """GET a v5 endpoint (path like 'shows/showyear/1997.json') and return the data list."""
        url = f"{BASE_URL}/{path.lstrip('/')}"
        query = {"apikey": self.api_key}
        if params:
            query.update(params)

        backoff = 1.0
        for attempt in range(max_retries):
            resp = self.session.get(url, params=query, timeout=30)
            if resp.status_code == 429 or resp.status_code >= 500:
                if attempt == max_retries - 1:
                    resp.raise_for_status()
                time.sleep(backoff)
                backoff *= 2
                continue
            resp.raise_for_status()
            payload = resp.json()
            if isinstance(payload, dict) and payload.get("error"):
                raise PhishApiError(f"{url}: {payload.get('error_message')}")
            data = payload.get("data", payload) if isinstance(payload, dict) else payload
            return data or []

        raise PhishApiError(f"Exhausted retries for {url}")
