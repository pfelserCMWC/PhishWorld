import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS venues (
    venue_id    INTEGER PRIMARY KEY,
    name        TEXT,
    city        TEXT,
    state       TEXT,
    country     TEXT,
    latitude    REAL,
    longitude   REAL,
    geocode_status TEXT,
    notes       TEXT
);

CREATE TABLE IF NOT EXISTS shows (
    show_id     INTEGER PRIMARY KEY,
    show_date   TEXT NOT NULL,
    show_year   INTEGER,
    venue_id    INTEGER REFERENCES venues(venue_id),
    tour_name   TEXT,
    permalink   TEXT,
    notes       TEXT
);

CREATE TABLE IF NOT EXISTS setlist_entries (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    show_id     INTEGER NOT NULL REFERENCES shows(show_id),
    set_label   TEXT,
    position    INTEGER,
    song        TEXT,
    transition  TEXT,
    footnote    TEXT
);

CREATE TABLE IF NOT EXISTS venue_photos (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    venue_id            INTEGER NOT NULL REFERENCES venues(venue_id),
    title               TEXT,
    image_url           TEXT,
    thumbnail_url       TEXT,
    source              TEXT DEFAULT 'wikimedia_commons',
    license              TEXT,
    attribution         TEXT,
    is_phish_specific   INTEGER DEFAULT 0,
    fetched_at          TEXT
);

CREATE TABLE IF NOT EXISTS attendance (
    username    TEXT NOT NULL,
    show_id     INTEGER NOT NULL REFERENCES shows(show_id),
    PRIMARY KEY (username, show_id)
);

CREATE INDEX IF NOT EXISTS idx_shows_venue ON shows(venue_id);
CREATE INDEX IF NOT EXISTS idx_shows_year ON shows(show_year);
CREATE INDEX IF NOT EXISTS idx_shows_date ON shows(show_date);
CREATE INDEX IF NOT EXISTS idx_setlist_show ON setlist_entries(show_id);
CREATE INDEX IF NOT EXISTS idx_venues_geocode_status ON venues(geocode_status);
CREATE INDEX IF NOT EXISTS idx_venue_photos_venue ON venue_photos(venue_id);
CREATE INDEX IF NOT EXISTS idx_attendance_username ON attendance(username);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def upsert_venue(conn, venue_id, name, city, state, country, notes=None) -> None:
    conn.execute(
        """
        INSERT INTO venues (venue_id, name, city, state, country, notes, geocode_status)
        VALUES (?, ?, ?, ?, ?, ?, 'pending')
        ON CONFLICT(venue_id) DO UPDATE SET
            name=excluded.name,
            city=excluded.city,
            state=excluded.state,
            country=excluded.country,
            notes=excluded.notes
        """,
        (venue_id, name, city, state, country, notes),
    )


def upsert_show(conn, show_id, show_date, show_year, venue_id, tour_name, permalink, notes=None) -> None:
    conn.execute(
        """
        INSERT INTO shows (show_id, show_date, show_year, venue_id, tour_name, permalink, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(show_id) DO UPDATE SET
            show_date=excluded.show_date,
            show_year=excluded.show_year,
            venue_id=excluded.venue_id,
            tour_name=excluded.tour_name,
            permalink=excluded.permalink,
            notes=excluded.notes
        """,
        (show_id, show_date, show_year, venue_id, tour_name, permalink, notes),
    )


def replace_setlist(conn, show_id, entries: list[dict]) -> None:
    conn.execute("DELETE FROM setlist_entries WHERE show_id = ?", (show_id,))
    conn.executemany(
        """
        INSERT INTO setlist_entries (show_id, set_label, position, song, transition, footnote)
        VALUES (:show_id, :set_label, :position, :song, :transition, :footnote)
        """,
        [{**e, "show_id": show_id} for e in entries],
    )


def venues_needing_geocode(conn):
    return conn.execute(
        "SELECT venue_id, name, city, state, country FROM venues WHERE geocode_status = 'pending'"
    ).fetchall()


def set_venue_coordinates(conn, venue_id, latitude, longitude, status) -> None:
    conn.execute(
        "UPDATE venues SET latitude = ?, longitude = ?, geocode_status = ? WHERE venue_id = ?",
        (latitude, longitude, status, venue_id),
    )


def venues_missing_photos(conn):
    return conn.execute(
        """
        SELECT v.venue_id, v.name, v.city, v.state, v.country
        FROM venues v
        LEFT JOIN venue_photos p ON p.venue_id = v.venue_id
        WHERE p.id IS NULL
        ORDER BY v.venue_id
        """
    ).fetchall()


def insert_venue_photo(
    conn,
    venue_id,
    title,
    image_url,
    thumbnail_url,
    license,
    attribution,
    is_phish_specific,
    fetched_at,
    source="wikimedia_commons",
) -> None:
    conn.execute(
        """
        INSERT INTO venue_photos
            (venue_id, title, image_url, thumbnail_url, source, license, attribution,
             is_phish_specific, fetched_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            venue_id,
            title,
            image_url,
            thumbnail_url,
            source,
            license,
            attribution,
            1 if is_phish_specific else 0,
            fetched_at,
        ),
    )


def replace_attendance(conn, username, show_ids: list[int]) -> None:
    conn.execute("DELETE FROM attendance WHERE username = ?", (username,))
    conn.executemany(
        "INSERT INTO attendance (username, show_id) VALUES (?, ?)",
        [(username, show_id) for show_id in show_ids],
    )


def mark_venue_no_photo(conn, venue_id, fetched_at) -> None:
    """Insert a placeholder row so a venue with no found photo isn't retried every run."""
    conn.execute(
        """
        INSERT INTO venue_photos
            (venue_id, title, image_url, thumbnail_url, source, license, attribution,
             is_phish_specific, fetched_at)
        VALUES (?, NULL, NULL, NULL, 'none_found', NULL, NULL, 0, ?)
        """,
        (venue_id, fetched_at),
    )
