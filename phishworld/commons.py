import time

import requests

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "PhishWorld/1.0 (phish show GIS project; contact: repo owner via GitHub)"
MIN_INTERVAL_SECONDS = 0.5
THUMB_WIDTH = 800


class CommonsClient:
    def __init__(self, session: requests.Session | None = None):
        self.session = session or requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self._last_request_time = 0.0

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request_time
        if elapsed < MIN_INTERVAL_SECONDS:
            time.sleep(MIN_INTERVAL_SECONDS - elapsed)

    def _get(self, params: dict) -> dict:
        self._throttle()
        try:
            resp = self.session.get(COMMONS_API, params={**params, "format": "json"}, timeout=15)
            self._last_request_time = time.monotonic()
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException:
            return {}

    def search_files(self, query: str, limit: int = 3) -> list[str]:
        data = self._get(
            {
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srnamespace": 6,  # File: namespace
                "srlimit": limit,
            }
        )
        results = data.get("query", {}).get("search", [])
        return [r["title"] for r in results]

    def get_image_info(self, title: str) -> dict | None:
        data = self._get(
            {
                "action": "query",
                "titles": title,
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "iiurlwidth": THUMB_WIDTH,
            }
        )
        pages = data.get("query", {}).get("pages", {})
        for page in pages.values():
            infos = page.get("imageinfo")
            if not infos:
                continue
            info = infos[0]
            meta = info.get("extmetadata", {})
            return {
                "title": title,
                "image_url": info.get("url"),
                "thumbnail_url": info.get("thumburl") or info.get("url"),
                "license": meta.get("LicenseShortName", {}).get("value"),
                "attribution": meta.get("Artist", {}).get("value") or meta.get("Credit", {}).get("value"),
            }
        return None

    def find_venue_photo(self, name: str, city: str | None, state: str | None, country: str | None):
        """Try a Phish-specific photo first, then fall back to a general venue photo.
        Returns (info_dict, is_phish_specific) or (None, False) if nothing found.
        """
        location = ", ".join(b for b in (city, state, country) if b)

        phish_queries = [
            f"{q} filetype:bitmap"
            for q in (f"Phish {name}", f"Phish concert {name} {location}")
            if name
        ]
        for q in phish_queries:
            for title in self.search_files(q):
                info = self.get_image_info(title)
                if info and info.get("image_url"):
                    return info, True

        general_queries = [
            f"{q} filetype:bitmap" for q in (f"{name} {location}", name, location) if q and q.strip()
        ]
        for q in general_queries:
            for title in self.search_files(q):
                info = self.get_image_info(title)
                if info and info.get("image_url"):
                    return info, False

        return None, False
