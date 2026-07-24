import argparse

from phishworld import config, db
from phishworld.api_client import PhishApiClient
from phishworld.attendance import fetch_attendance


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch a phish.net user's show attendance.")
    parser.add_argument("username", help="phish.net username, e.g. RamrodTheDestroyer")
    args = parser.parse_args()

    conn = db.connect(config.DB_PATH)
    client = PhishApiClient()

    rows = fetch_attendance(client, args.username)
    show_ids = [r["showid"] for r in rows]
    db.replace_attendance(conn, args.username, show_ids)
    conn.commit()
    conn.close()

    print(f"{args.username}: {len(show_ids)} shows attended")


if __name__ == "__main__":
    main()
