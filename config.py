import os

from dotenv import load_dotenv

load_dotenv()


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable {name}, check your .env file")
    return value


BOT_TOKEN = _require("BOT_TOKEN")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = _require("DB_NAME")
DB_USER = _require("DB_USER")
DB_PASSWORD = _require("DB_PASSWORD")

CHECK_INTERVAL_MINUTES = int(os.getenv("CHECK_INTERVAL_MINUTES", "15"))

SCRAPER_MIN_DELAY = float(os.getenv("SCRAPER_MIN_DELAY", "1.5"))
SCRAPER_JITTER = float(os.getenv("SCRAPER_JITTER", "1.0"))
SCRAPER_MAX_RETRIES = int(os.getenv("SCRAPER_MAX_RETRIES", "3"))

_admin_ids_raw = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = {int(x) for x in _admin_ids_raw.split(",") if x.strip()}

_admin_group_id_raw = os.getenv("ADMIN_GROUP_ID", "")
ADMIN_GROUP_ID = int(_admin_group_id_raw) if _admin_group_id_raw.strip() else None
