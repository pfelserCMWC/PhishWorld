import argparse
import time

from phishworld import config, db
from phishworld.api_client import PhishApiClient
from phishworld.fetch import (
    fetch_setlists_for_year,
    fetch_shows_for_year,
    setlist_entry_to_record,
    show_to_records,
    year_range,
)
from phishworld.geocode import Geocoder

REQUEST_PAUSE_SECONDS = 0.3


def fetch_shows_and_setlists(conn, client: PhishApiClient, start_year: int, end_year: int) -> None:
    for year in range(start_year, end_year + 1):
        shows = fetch_shows_for_year(client, year)
        time.sleep(REQUEST_PAUSE_SECONDS)
        for show in shows:
            venue, show_record = show_to_records(show)
            db.upsert_venue(conn, **venue)
            db.upsert_show(conn, **show_record)

        setlist_rows = fetch_setlists_for_year(client, year)
        time.sleep(REQUEST_PAUSE_SECONDS)
        entries_by_show: dict[int, list[dict]] = {}
        for row in setlist_rows:
            entries_by_show.setdefault(row["showid"], []).append(setlist_entry_to_record(row))
        for show_id, entries in entries_by_show.items():
            entries.sort(key=lambda e: (e["set_label"] or "", e["position"] or 0))
            db.replace_setlist(conn, show_id, entries)

        conn.commit()
        print(f"  {year}: {len(shows)} shows, {len(entries_by_show)} setlists fetched")


def geocode_venues(conn) -> None:
    pending = db.venues_needing_geocode(conn)
    geocoder = Geocoder()
    ok = not_found = errors = 0
    for venue_id, name, city, state, country in pending:
        lat, lon, status = geocoder.geocode(name, city, state, country)
        db.set_venue_coordinates(conn, venue_id, lat, lon, status)
        if status == "ok":
            ok += 1
        elif status == "not_found":
            not_found += 1
        else:
            errors += 1
        conn.commit()
    print(f"  Geocoded: {ok} ok, {not_found} not found, {errors} errors ({len(pending)} total)")


def print_summary(conn) -> None:
    show_count = conn.execute("SELECT COUNT(*) FROM shows").fetchone()[0]
    date_range = conn.execute("SELECT MIN(show_date), MAX(show_date) FROM shows").fetchone()
    setlist_count = conn.execute("SELECT COUNT(*) FROM setlist_entries").fetchone()[0]
    venue_count = conn.execute("SELECT COUNT(*) FROM venues").fetchone()[0]
    geocoded_count = conn.execute(
        "SELECT COUNT(*) FROM venues WHERE geocode_status = 'ok'"
    ).fetchone()[0]
    print("\n=== PhishWorld database summary ===")
    print(f"Shows:            {show_count} ({date_range[0]} to {date_range[1]})")
    print(f"Setlist entries:  {setlist_count}")
    print(f"Venues:           {venue_count} ({geocoded_count} geocoded)")
    print(f"DB file:          {config.DB_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the PhishWorld SQLite database.")
    parser.add_argument("--start-year", type=int, default=config.FIRST_SHOW_YEAR)
    parser.add_argument("--end-year", type=int, default=None)
    parser.add_argument("--skip-fetch", action="store_true", help="Skip fetching shows/setlists")
    parser.add_argument("--skip-geocode", action="store_true", help="Skip geocoding venues")
    args = parser.parse_args()

    conn = db.connect(config.DB_PATH)
    client = PhishApiClient()

    end_year = args.end_year or max(year_range(args.start_year))

    if not args.skip_fetch:
        print(f"Fetching shows + setlists for {args.start_year}-{end_year}...")
        fetch_shows_and_setlists(conn, client, args.start_year, end_year)

    if not args.skip_geocode:
        print("Geocoding venues...")
        geocode_venues(conn)

    print_summary(conn)
    conn.close()


if __name__ == "__main__":
    main()
