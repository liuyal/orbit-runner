# ================================================================
# Orbit API
# Description: FastAPI backend for the Orbit application.
# Author: Jerry
# License: MIT
# ================================================================

# app/app_def.py

import os
import pathlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from dotenv import load_dotenv


class DBTarget(str, Enum):
    RUNNERS = "RUNNERS"
    ALL = "ALL"


@dataclass
class DBIndex:
    keys: list[tuple[str, int]]
    index_name: str


@dataclass
class DBCollection:
    name: str
    schema: Optional[dict] = field(default_factory=dict)
    index: Optional[DBIndex] = None


@dataclass
class DB:
    name: str
    collections: list[DBCollection]


# Global Constants
API_VERSION = "v1"

# Directories
ORBIT_ROOT_DIR = pathlib.Path(__file__).parents[2]
BACKEND_DIR = pathlib.Path(__file__).parents[1]
TMP_DIR = BACKEND_DIR / 'tmp'
TMP_DIR.mkdir(parents=True, exist_ok=True)

# Load environment variables from .env file
if (ORBIT_ROOT_DIR / 'env' / '.env').exists():
    load_dotenv(ORBIT_ROOT_DIR / 'env' / '.env')

# GitHub Configuration Constants
try:
    GITHUB_REPOSITORY = [m.strip() for m in os.getenv("GITHUB_REPOSITORY").split(",")]

except Exception as err:
    GITHUB_REPOSITORY = []

GITHUB_API_URL = os.getenv("GITHUB_API_URL", "").strip()
GITHUB_OWNER = os.getenv("GITHUB_OWNER", "").strip()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()

# MongoDB Connection Details
MONGODB_HOST = os.getenv("MONGODB_HOST", "localhost").strip()
MONGODB_PORT = os.getenv("MONGODB_PORT", "27017").strip()
MONGODB_USER = os.getenv("MONGODB_USER", "admin").strip()
MONGODB_PASS = os.getenv("MONGODB_PASS", "password").strip()
MONGODB_URL = f"mongodb://{MONGODB_USER}:{MONGODB_PASS}@{MONGODB_HOST}:{MONGODB_PORT}"

# DB Constants
DB_RESET_TOKEN = os.getenv("DB_RESET_TOKEN", "default").strip()
DB_CORE = "orbit"

# Runner Constants
API_QUERY_INTERVAL = 60
RUNNER_STATUS_CACHE = "runner_status_cache"

# DB COLLECTIONS - RUNNER
# DB_COLLECTION_RUNNERS_TIMESTAMP_STATS = DBCollection(name="timestamp-stats")
DB_COLLECTION_RUNNERS_STATS_HISTORIC = DBCollection(name="runner-stats-historic")
# DB_COLLECTION_RUNNERS_STATS_CURRENT = DBCollection(name="runner-stats-current")
# DB_COLLECTION_RUNNERS_BUSY_STATS = DBCollection(name="runners-stats-busy")
# DB_COLLECTION_RUNNERS_BUSY_STATS_BY_JOB = DBCollection(name="runners-stats-busy-by-job")
# DB_COLLECTION_RUNNERS_ONLINE_STATS = DBCollection(name="runners-stats-online")
# DB_COLLECTION_USER_LEADERBOARD_STATS = DBCollection(name="user-leaderboard-stats")

DB_NAME_RUNNERS = DB(
    name=f"{DB_CORE}-runners",
    collections=[
        # DB_COLLECTION_RUNNERS_TIMESTAMP_STATS,
        DB_COLLECTION_RUNNERS_STATS_HISTORIC,
        # DB_COLLECTION_RUNNERS_STATS_CURRENT,
        # DB_COLLECTION_RUNNERS_BUSY_STATS,
        # DB_COLLECTION_RUNNERS_BUSY_STATS_BY_JOB,
        # DB_COLLECTION_RUNNERS_ONLINE_STATS,
        # DB_COLLECTION_USER_LEADERBOARD_STATS
    ]
)

# DB Mapping
DB_ALL = [DB_NAME_RUNNERS]
