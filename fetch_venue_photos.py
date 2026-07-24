import argparse
import datetime

from phishworld import config, db
from phishworld.commons import CommonsClient


def run(conn, limit: int | None = None) -> None:
    client = CommonsClient()
    pending = db.venues_missing_photos(conn)
    if limit:
        pending = pending[:limit]

    phish_specific = generic = none_found = 0
    for venue_id, name, city, state, country in pending:
        info, is_phish_specific = client.find_venue_photo(name, city, state, country)
        now = datetime.datetime.utcnow().isoformat()
        if info:
            db.insert_venue_photo(
                conn,
                venue_id,
                info["title"],
                info["image_url"],
                info["thumbnail_url"],
                info["license"],
                info["attribution"],
                is_phish_specific,
                now,
            )
            if is_phish_specific:
                phish_specific += 1
            else:
                generic += 1
        else:
            db.mark_venue_no_photo(conn, venue_id, now)
            none_found += 1
        conn.commit()

    print(
        f"Photos: {phish_specific} Phish-specific, {generic} generic venue photo, "
        f"{none_found} none found ({len(pending)} venues processed)"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch venue photos from Wikimedia Commons.")
    parser.add_argument("--limit", type=int, default=None, help="Only process N venues (for testing)")
    args = parser.parse_args()

    conn = db.connect(config.DB_PATH)
    run(conn, limit=args.limit)
    conn.close()


if __name__ == "__main__":
    main()
