"""Build a File Geodatabase of Phish venue points from data/phishworld.db.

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
FEATURE_CLASS = "Venues"


def fetch_venue_rows():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        """
        SELECT
            v.venue_id,
            v.name,
            v.city,
            v.state,
            v.country,
            v.latitude,
            v.longitude,
            COUNT(s.show_id) AS show_count,
            MIN(s.show_date) AS first_show_date,
            MAX(s.show_date) AS last_show_date
        FROM venues v
        LEFT JOIN shows s ON s.venue_id = v.venue_id
        WHERE v.geocode_status = 'ok'
        GROUP BY v.venue_id
        """
    ).fetchall()
    conn.close()
    return rows


def build_gdb(rows) -> None:
    GDB_FOLDER.mkdir(parents=True, exist_ok=True)
    if arcpy.Exists(str(GDB_PATH)):
        arcpy.management.Delete(str(GDB_PATH))
    arcpy.management.CreateFileGDB(str(GDB_FOLDER), GDB_NAME)

    sr = arcpy.SpatialReference(4326)  # WGS84, matches Nominatim lat/long
    arcpy.management.CreateFeatureclass(
        str(GDB_PATH), FEATURE_CLASS, "POINT", spatial_reference=sr
    )
    fc = str(GDB_PATH / FEATURE_CLASS)

    arcpy.management.AddField(fc, "VenueID", "LONG")
    arcpy.management.AddField(fc, "Name", "TEXT", field_length=255)
    arcpy.management.AddField(fc, "City", "TEXT", field_length=100)
    arcpy.management.AddField(fc, "State", "TEXT", field_length=50)
    arcpy.management.AddField(fc, "Country", "TEXT", field_length=100)
    arcpy.management.AddField(fc, "ShowCount", "LONG")
    arcpy.management.AddField(fc, "FirstShowDate", "TEXT", field_length=10)
    arcpy.management.AddField(fc, "LastShowDate", "TEXT", field_length=10)

    fields = [
        "SHAPE@XY",
        "VenueID",
        "Name",
        "City",
        "State",
        "Country",
        "ShowCount",
        "FirstShowDate",
        "LastShowDate",
    ]
    with arcpy.da.InsertCursor(fc, fields) as cursor:
        for venue_id, name, city, state, country, lat, lon, show_count, first_date, last_date in rows:
            cursor.insertRow(((lon, lat), venue_id, name, city, state, country, show_count, first_date, last_date))


def main() -> None:
    rows = fetch_venue_rows()
    build_gdb(rows)
    print(f"Wrote {len(rows)} venue points to {GDB_PATH}\\{FEATURE_CLASS}")


if __name__ == "__main__":
    main()
