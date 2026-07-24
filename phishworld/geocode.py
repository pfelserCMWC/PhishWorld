import time

import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "PhishWorld/1.0 (phish show GIS project; contact: repo owner via GitHub)"
MIN_INTERVAL_SECONDS = 1.1  # Nominatim usage policy: max 1 request/second


class Geocoder:
    def __init__(self, session: requests.Session | None = None):
        self.session = session or requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self._last_request_time = 0.0

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request_time
        if elapsed < MIN_INTERVAL_SECONDS:
            time.sleep(MIN_INTERVAL_SECONDS - elapsed)

    def geocode(self, name: str, city: str | None, state: str | None, country: str | None):
        """Returns (latitude, longitude, status). status is 'ok', 'not_found', or 'error'."""
        queries = []
        location_bits = ", ".join(b for b in (city, state, country) if b)
        if name and location_bits:
            queries.append(f"{name}, {location_bits}")
        if location_bits:
            queries.append(location_bits)

        for q in queries:
            self._throttle()
            try:
                resp = self.session.get(
                    NOMINATIM_URL,
                    params={"q": q, "format": "jsonv2", "limit": 1},
                    timeout=15,
                )
                self._last_request_time = time.monotonic()
                resp.raise_for_status()
                results = resp.json()
            except requests.RequestException:
                return None, None, "error"

            if results:
                return float(results[0]["lat"]), float(results[0]["lon"]), "ok"

        return None, None, "not_found"
