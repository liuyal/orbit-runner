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
    unique: bool = True


@dataclass
class DBCollection:
    name: str
    schema: Optional[dict] = field(default_factory=dict)
    index: Optional[DBIndex] = None
    extra_indexes: list[DBIndex] = field(default_factory=list)


@dataclass
class DB:
    name: str
    collections: list[DBCollection]


# Global Constants
API_VERSION = "v1"
CACHE_MAX_SIZE = 256
CACHE_TTL_SECONDS = 60

# Directory Constants
ORBIT_ROOT_DIR = pathlib.Path(__file__).parents[2]
BACKEND_DIR = pathlib.Path(__file__).parents[1]
TMP_DIR = BACKEND_DIR / 'tmp'
TMP_DIR.mkdir(parents=True, exist_ok=True)

# Load environment variables from .env file
if (ORBIT_ROOT_DIR / 'env' / '.env').exists():
    load_dotenv(ORBIT_ROOT_DIR / 'env' / '.env')

# GitHub Configuration Constants
GITHUB_API_URL = os.getenv("GITHUB_API_URL", "").strip()
GITHUB_OWNER = os.getenv("GITHUB_OWNER", "").strip()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
GITHUB_REPOSITORY = [
    repository.strip()
    for repository in os.getenv("GITHUB_REPOSITORY", "").split(",")
    if repository.strip()
]

# MongoDB Connection Details
MONGODB_HOST = os.getenv("MONGODB_HOST", "localhost").strip()
MONGODB_PORT = os.getenv("MONGODB_PORT", "27017").strip()
MONGODB_USER = os.getenv("MONGODB_USER", "admin").strip()
MONGODB_PASS = os.getenv("MONGODB_PASS", "password").strip()
MONGODB_URL = f"mongodb://{MONGODB_USER}:{MONGODB_PASS}@{MONGODB_HOST}:{MONGODB_PORT}"
MONGODB_RESET_TOKEN = os.getenv("MONGODB_RESET_TOKEN", "default").strip()

# Runner Constants
API_QUERY_INTERVAL = 60
RUNNER_STATUS_CACHE = "runners_status_cache"

# DB Constants
DB_CORE = "orbit"

# DB COLLECTIONS - RUNNER
DB_COLLECTION_RUNNERS_STATS_DISTINCT = DBCollection(
    name="runners-stats-distinct",
    index=DBIndex(
        keys=[("name", 1)],
        index_name="name_unique"
    )
)
DB_COLLECTION_RUNNERS_STATS_HISTORIC = DBCollection(
    name="runners-stats-historic",
    index=DBIndex(
        keys=[("name", 1), ("status", 1)],
        index_name="name_status_idx",
        unique=False
    ),
    extra_indexes=[
        DBIndex(
            keys=[("queried_ts", 1)],
            index_name="queried_ts_idx",
            unique=False
        ),
        # Covers the job-stats aggregation so it never has to fetch documents
        DBIndex(
            keys=[("name", 1), ("job", 1)],
            index_name="name_job_idx",
            unique=False
        )
    ]
)
DB_COLLECTION_RUNNERS_STATS_BUSY = DBCollection(
    name="runners-stats-busy"
)
DB_COLLECTION_RUNNERS_STATS_ONLINE = DBCollection(
    name="runners-stats-online",
    index=DBIndex(
        keys=[("name", 1)],
        index_name="name_unique"
    )
)
DB_COLLECTION_RUNNERS_STATS_JOB = DBCollection(
    name="runners-stats-job"
)
DB_COLLECTION_RUNNERS_STATS_UTILIZATION = DBCollection(
    name="runners-stats-utilization"
)
DB_COLLECTION_RUNNERS_STATS_LEADERBOARD = DBCollection(
    name="runners-stats-leaderboard"
)

DB_NAME_RUNNERS = DB(
    name=f"{DB_CORE}-runners",
    collections=[
        DB_COLLECTION_RUNNERS_STATS_DISTINCT,
        DB_COLLECTION_RUNNERS_STATS_HISTORIC,
        DB_COLLECTION_RUNNERS_STATS_BUSY,
        DB_COLLECTION_RUNNERS_STATS_ONLINE,
        DB_COLLECTION_RUNNERS_STATS_JOB,
        DB_COLLECTION_RUNNERS_STATS_LEADERBOARD,
        DB_COLLECTION_RUNNERS_STATS_UTILIZATION
    ]
)

# DB Mapping
DB_ALL = [DB_NAME_RUNNERS]
