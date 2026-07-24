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

## GIS export

`gis/build_gdb.py` builds a File Geodatabase (`gis/PhishWorld.gdb`, gitignored) with a `Venues`
point feature class (WGS84) — one point per geocoded venue, with `ShowCount`, `FirstShowDate`,
and `LastShowDate` attributes. Requires arcpy, so run it with the ArcGIS Pro Python environment:

```
"C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" gis\build_gdb.py
```
