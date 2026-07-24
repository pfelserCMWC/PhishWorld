import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PHISH_API_KEY = os.environ.get("PHISH_API_KEY")

REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = REPO_ROOT / "data" / "phishworld.db"

FIRST_SHOW_YEAR = 1983
