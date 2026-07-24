import datetime

from .api_client import PhishApiClient

TARGET_ARTIST = "Phish"


def fetch_shows_for_year(client: PhishApiClient, year: int) -> list[dict]:
    shows = client.get(f"shows/showyear/{year}.json", params={"order_by": "showdate"})
    return [s for s in shows if s.get("artist_name") == TARGET_ARTIST]


def fetch_setlists_for_year(client: PhishApiClient, year: int) -> list[dict]:
    entries = client.get(f"setlists/showyear/{year}.json", params={"order_by": "showdate"})
    return [e for e in entries if e.get("artist_name") == TARGET_ARTIST]


def show_to_records(show: dict):
    venue = {
        "venue_id": show.get("venueid"),
        "name": show.get("venue"),
        "city": show.get("city"),
        "state": show.get("state"),
        "country": show.get("country"),
        "notes": None,
    }
    show_record = {
        "show_id": show.get("showid"),
        "show_date": show.get("showdate"),
        "show_year": show.get("showyear"),
        "venue_id": show.get("venueid"),
        "tour_name": show.get("tour_name"),
        "permalink": show.get("permalink"),
        "notes": show.get("setlist_notes"),
    }
    return venue, show_record


def setlist_entry_to_record(entry: dict) -> dict:
    trans_mark = entry.get("trans_mark")
    return {
        "set_label": entry.get("set"),
        "position": entry.get("position"),
        "song": entry.get("song"),
        "transition": trans_mark.strip() if trans_mark else None,
        "footnote": entry.get("footnote") or None,
    }


def year_range(first_year: int) -> range:
    current_year = datetime.date.today().year
    return range(first_year, current_year + 1)
