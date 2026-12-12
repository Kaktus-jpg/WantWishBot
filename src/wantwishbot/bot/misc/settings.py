import os

from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = {int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()}
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
DATABASE_PATH = os.getenv("DATABASE_PATH", "data/wantwishbot.sqlite3")
