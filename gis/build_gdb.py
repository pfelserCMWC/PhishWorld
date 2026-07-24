"""Build a File Geodatabase of Phish venues, shows, and setlists from data/phishworld.db.

Must be run with the ArcGIS Pro Python environment (arcpy), e.g.:
    "C:\\Program Files\\ArcGIS\\Pro\\bin\\Python\\envs\\arcgispro-py3\\python.exe" gis\\build_gdb.py
"""
import sqlite3
from pathlib import Path

import arcpy

REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = REPO_ROOT / "data" / "phishworld.db"
GDB_FOLDER = REPO_ROOT / "gis"
GDB_NAME = "PhishWorld.gdb"
GDB_PATH = GDB_FOLDER / GDB_NAME

VENUES_FC = "Venues"
SHOWS_FC = "Shows"
SETLIST_TABLE = "SetlistEntries"
RELATIONSHIP_CLASS = "Shows_SetlistEntries"
ATTENDED_FC = "AttendedShows"

SR = arcpy.SpatialReference(4326)  # WGS84, matches Nominatim lat/long


def fetch_venue_rows(conn):
    return conn.execute(
        """
        SELECT
            v.venue_id, v.name, v.city, v.state, v.country, v.latitude, v.longitude,
            COUNT(s.show_id) AS show_count,
            MIN(s.show_date) AS first_show_date,
            MAX(s.show_date) AS last_show_date
        FROM venues v
        LEFT JOIN shows s ON s.venue_id = v.venue_id
        WHERE v.geocode_status = 'ok'
        GROUP BY v.venue_id
        """
    ).fetchall()


def fetch_show_rows(conn):
    """Shows joined to their venue's coordinates. Shows at ungeocoded venues are excluded
    (no geometry to place them at) but still appear in full in the SetlistEntries table."""
    return conn.execute(
        """
        SELECT
            s.show_id, s.show_date, s.show_year, s.venue_id, v.name, v.city, v.state, v.country,
            s.tour_name, s.permalink, s.notes, v.latitude, v.longitude
        FROM shows s
        JOIN venues v ON v.venue_id = s.venue_id
        WHERE v.geocode_status = 'ok'
        ORDER BY s.show_date
        """
    ).fetchall()


def fetch_attended_show_rows(conn):
    """Attended shows joined to their venue's coordinates, across all usernames fetched
    into the attendance table so far (see fetch_attendance.py)."""
    return conn.execute(
        """
        SELECT
            a.username, s.show_id, s.show_date, s.show_year, s.venue_id, v.name, v.city,
            v.state, v.country, s.tour_name, s.permalink, s.notes, v.latitude, v.longitude
        FROM attendance a
        JOIN shows s ON s.show_id = a.show_id
        JOIN venues v ON v.venue_id = s.venue_id
        WHERE v.geocode_status = 'ok'
        ORDER BY a.username, s.show_date
        """
    ).fetchall()


def fetch_setlist_rows(conn):
    return conn.execute(
        """
        SELECT show_id, set_label, position, song, transition, footnote
        FROM setlist_entries
        ORDER BY show_id, set_label, position
        """
    ).fetchall()


def create_gdb() -> None:
    GDB_FOLDER.mkdir(parents=True, exist_ok=True)
    if arcpy.Exists(str(GDB_PATH)):
        arcpy.management.Delete(str(GDB_PATH))
    arcpy.management.CreateFileGDB(str(GDB_FOLDER), GDB_NAME)


def build_venues_fc(rows) -> None:
    arcpy.management.CreateFeatureclass(str(GDB_PATH), VENUES_FC, "POINT", spatial_reference=SR)
    fc = str(GDB_PATH / VENUES_FC)

    arcpy.management.AddField(fc, "VenueID", "LONG")
    arcpy.management.AddField(fc, "Name", "TEXT", field_length=255)
    arcpy.management.AddField(fc, "City", "TEXT", field_length=100)
    arcpy.management.AddField(fc, "State", "TEXT", field_length=50)
    arcpy.management.AddField(fc, "Country", "TEXT", field_length=100)
    arcpy.management.AddField(fc, "ShowCount", "LONG")
    arcpy.management.AddField(fc, "FirstShowDate", "TEXT", field_length=10)
    arcpy.management.AddField(fc, "LastShowDate", "TEXT", field_length=10)

    fields = [
        "SHAPE@XY", "VenueID", "Name", "City", "State", "Country",
        "ShowCount", "FirstShowDate", "LastShowDate",
    ]
    with arcpy.da.InsertCursor(fc, fields) as cursor:
        for venue_id, name, city, state, country, lat, lon, show_count, first_date, last_date in rows:
            cursor.insertRow(((lon, lat), venue_id, name, city, state, country, show_count, first_date, last_date))


def build_shows_fc(rows) -> None:
    arcpy.management.CreateFeatureclass(str(GDB_PATH), SHOWS_FC, "POINT", spatial_reference=SR)
    fc = str(GDB_PATH / SHOWS_FC)

    arcpy.management.AddField(fc, "ShowID", "LONG")
    arcpy.management.AddField(fc, "ShowDate", "TEXT", field_length=10)
    arcpy.management.AddField(fc, "ShowYear", "LONG")
    arcpy.management.AddField(fc, "VenueID", "LONG")
    arcpy.management.AddField(fc, "VenueName", "TEXT", field_length=255)
    arcpy.management.AddField(fc, "City", "TEXT", field_length=100)
    arcpy.management.AddField(fc, "State", "TEXT", field_length=50)
    arcpy.management.AddField(fc, "Country", "TEXT", field_length=100)
    arcpy.management.AddField(fc, "TourName", "TEXT", field_length=255)
    arcpy.management.AddField(fc, "Permalink", "TEXT", field_length=255)
    arcpy.management.AddField(fc, "Notes", "TEXT", field_length=4000)

    fields = [
        "SHAPE@XY", "ShowID", "ShowDate", "ShowYear", "VenueID", "VenueName",
        "City", "State", "Country", "TourName", "Permalink", "Notes",
    ]
    with arcpy.da.InsertCursor(fc, fields) as cursor:
        for show_id, show_date, show_year, venue_id, venue_name, city, state, country, tour_name, permalink, notes, lat, lon in rows:
            cursor.insertRow((
                (lon, lat), show_id, show_date, show_year, venue_id, venue_name,
                city, state, country, tour_name, permalink, notes,
            ))


def build_attended_shows_fc(rows) -> None:
    arcpy.management.CreateFeatureclass(str(GDB_PATH), ATTENDED_FC, "POINT", spatial_reference=SR)
    fc = str(GDB_PATH / ATTENDED_FC)

    arcpy.management.AddField(fc, "Username", "TEXT", field_length=100)
    arcpy.management.AddField(fc, "ShowID", "LONG")
    arcpy.management.AddField(fc, "ShowDate", "TEXT", field_length=10)
    arcpy.management.AddField(fc, "ShowYear", "LONG")
    arcpy.management.AddField(fc, "VenueID", "LONG")
    arcpy.management.AddField(fc, "VenueName", "TEXT", field_length=255)
    arcpy.management.AddField(fc, "City", "TEXT", field_length=100)
    arcpy.management.AddField(fc, "State", "TEXT", field_length=50)
    arcpy.management.AddField(fc, "Country", "TEXT", field_length=100)
    arcpy.management.AddField(fc, "TourName", "TEXT", field_length=255)
    arcpy.management.AddField(fc, "Permalink", "TEXT", field_length=255)
    arcpy.management.AddField(fc, "Notes", "TEXT", field_length=4000)

    fields = [
        "SHAPE@XY", "Username", "ShowID", "ShowDate", "ShowYear", "VenueID", "VenueName",
        "City", "State", "Country", "TourName", "Permalink", "Notes",
    ]
    with arcpy.da.InsertCursor(fc, fields) as cursor:
        for username, show_id, show_date, show_year, venue_id, venue_name, city, state, country, tour_name, permalink, notes, lat, lon in rows:
            cursor.insertRow((
                (lon, lat), username, show_id, show_date, show_year, venue_id, venue_name,
                city, state, country, tour_name, permalink, notes,
            ))


def build_setlist_table(rows) -> None:
    arcpy.management.CreateTable(str(GDB_PATH), SETLIST_TABLE)
    table = str(GDB_PATH / SETLIST_TABLE)

    arcpy.management.AddField(table, "ShowID", "LONG")
    arcpy.management.AddField(table, "SetLabel", "TEXT", field_length=10)
    arcpy.management.AddField(table, "Position", "LONG")
    arcpy.management.AddField(table, "Song", "TEXT", field_length=255)
    arcpy.management.AddField(table, "Transition", "TEXT", field_length=10)
    arcpy.management.AddField(table, "Footnote", "TEXT", field_length=2000)

    fields = ["ShowID", "SetLabel", "Position", "Song", "Transition", "Footnote"]
    with arcpy.da.InsertCursor(table, fields) as cursor:
        for row in rows:
            cursor.insertRow(row)


def build_relationship_class() -> None:
    arcpy.management.CreateRelationshipClass(
        origin_table=str(GDB_PATH / SHOWS_FC),
        destination_table=str(GDB_PATH / SETLIST_TABLE),
        out_relationship_class=str(GDB_PATH / RELATIONSHIP_CLASS),
        relationship_type="SIMPLE",
        forward_label="Setlist",
        backward_label="Show",
        message_direction="NONE",
        cardinality="ONE_TO_MANY",
        attributed="NONE",
        origin_primary_key="ShowID",
        origin_foreign_key="ShowID",
    )


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    venue_rows = fetch_venue_rows(conn)
    show_rows = fetch_show_rows(conn)
    setlist_rows = fetch_setlist_rows(conn)
    attended_rows = fetch_attended_show_rows(conn)
    conn.close()

    create_gdb()
    build_venues_fc(venue_rows)
    build_shows_fc(show_rows)
    build_setlist_table(setlist_rows)
    build_relationship_class()

    print(f"Wrote {len(venue_rows)} venue points to {VENUES_FC}")
    print(f"Wrote {len(show_rows)} show points to {SHOWS_FC}")
    print(f"Wrote {len(setlist_rows)} setlist rows to {SETLIST_TABLE}")
    print(f"Created relationship class {RELATIONSHIP_CLASS} (Shows -> SetlistEntries on ShowID)")

    if attended_rows:
        build_attended_shows_fc(attended_rows)
        print(f"Wrote {len(attended_rows)} attended-show points to {ATTENDED_FC}")

    print(f"GDB: {GDB_PATH}")


if __name__ == "__main__":
    main()
