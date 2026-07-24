# PhishWorld

A SQLite database of every Phish show: date, venue, location (city/state/country + lat/long
coordinates), and full setlists. Built as a foundation for a future GIS-based viewer/map of
Phish tour history.

## Data sources

- Show, venue, and setlist data comes from the official [Phish.net API v5](https://docs.phish.net/).
- Venue coordinates are geocoded from venue name + city/state/country via
  [OpenStreetMap Nominatim](https://nominatim.org/) (free, rate-limited to 1 req/sec).

## Setup

1. Request a free API key at https://phish.net/api/keys.
2. Copy `.env.example` to `.env` and fill in your key:
   ```
   PHISH_API_KEY=your_key_here
   ```
3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

## Build the database

```
python build_database.py
```

This fetches every show and setlist year by year (1983-present) from the API, then geocodes
every unique venue. It writes `data/phishworld.db` (gitignored — rebuild locally, don't commit it
unless you want to share a snapshot).

Useful flags for partial runs:

- `--start-year 2020 --end-year 2024` — only fetch a subset of years
- `--skip-fetch` — only run the geocoding pass (e.g. after adding new venues)
- `--skip-geocode` — only fetch show/setlist data, skip geocoding

## Schema

- `venues(venue_id, name, city, state, country, latitude, longitude, geocode_status, notes)`
- `shows(show_id, show_date, show_year, venue_id, tour_name, permalink, notes)`
- `setlist_entries(id, show_id, set_label, position, song, transition, footnote)`
- `venue_photos(id, venue_id, title, image_url, thumbnail_url, source, license, attribution, is_phish_specific, fetched_at)`
- `attendance(username, show_id)`

## Track a user's attended shows

```
python fetch_attendance.py <phish.net username>
```

Pulls that user's attendance list from Phish.net's public per-username attendance endpoint (no
login required) and stores it in the `attendance` table. Note this includes any future shows the
user has marked themselves as attending on phish.net, not just past ones. Re-run anytime to
refresh; multiple usernames can be tracked side by side.

## GIS export

`gis/build_gdb.py` builds a File Geodatabase (`gis/PhishWorld.gdb`, gitignored) with:

- `Venues` — point feature class (WGS84), one point per geocoded venue, with `ShowCount`,
  `FirstShowDate`, and `LastShowDate`
- `Shows` — point feature class (WGS84), one point per show at its venue's location, with
  `ShowDate`, `TourName`, `Permalink`, `Notes`, etc. (shows at the handful of ungeocoded venues
  are excluded here, but still present in `SetlistEntries`)
- `SetlistEntries` — non-spatial table, one row per song played, with `ShowID`, `SetLabel`,
  `Position`, `Song`, `Transition`, `Footnote`
- `Shows_SetlistEntries` — a relationship class (one-to-many on `ShowID`) so selecting a show in
  ArcGIS Pro lets you view its related setlist rows
- `AttendedShows` — point feature class (WGS84), one point per attended show per username tracked
  via `fetch_attendance.py` (only built if the `attendance` table has data)

Requires arcpy, so run it with the ArcGIS Pro Python environment (and make sure the GDB isn't
open in a current ArcGIS Pro map/project, or the rebuild will fail with a schema lock error):

```
"C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" gis\build_gdb.py
```
