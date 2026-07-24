from .api_client import PhishApiClient


def fetch_attendance(client: PhishApiClient, username: str) -> list[dict]:
    rows = client.get(f"attendance/username/{username}.json")
    return [r for r in rows if r.get("artist_name") == "Phish"]
