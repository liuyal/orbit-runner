# ================================================================
# Orbit API
# Description: FastAPI backend for the Orbit application.
# Author: Jerry
# License: MIT
# ================================================================

# routes/runner.py

import asyncio
import logging

from fastapi import (
    APIRouter,
    HTTPException,
    Request,
    Response,
    status
)

from backend.app.app_def import (
    API_VERSION,
    RUNNER_STATUS_CACHE,
    DB_NAME_RUNNERS,
    DB_COLLECTION_RUNNERS_STATS_DISTINCT,
    DB_COLLECTION_RUNNERS_STATS_HISTORIC,
    DB_COLLECTION_RUNNERS_STATS_ONLINE,
    DB_COLLECTION_RUNNERS_STATS_BUSY,
    DB_COLLECTION_RUNNERS_STATS_JOB,
    DB_COLLECTION_RUNNERS_STATS_LEADERBOARD,
    DB_COLLECTION_RUNNERS_STATS_UTILIZATION
)
from backend.app.cache import cache_get, cache_set
from backend.models.runner import Runner

router = APIRouter()

logger = logging.getLogger(__name__)

DB_NAME_RUNNERS = DB_NAME_RUNNERS.name
DB_COLLECTION_RUNNERS_STATS_HISTORIC = DB_COLLECTION_RUNNERS_STATS_HISTORIC.name
DB_COLLECTION_RUNNERS_STATS_DISTINCT = DB_COLLECTION_RUNNERS_STATS_DISTINCT.name
DB_COLLECTION_RUNNERS_STATS_ONLINE = DB_COLLECTION_RUNNERS_STATS_ONLINE.name
DB_COLLECTION_RUNNERS_STATS_BUSY = DB_COLLECTION_RUNNERS_STATS_BUSY.name
DB_COLLECTION_RUNNERS_STATS_JOB = DB_COLLECTION_RUNNERS_STATS_JOB.name
DB_COLLECTION_RUNNERS_STATS_LEADERBOARD = DB_COLLECTION_RUNNERS_STATS_LEADERBOARD.name
DB_COLLECTION_RUNNERS_STATS_UTILIZATION = DB_COLLECTION_RUNNERS_STATS_UTILIZATION.name

# #################################################################
#                        Helper Functions
# #################################################################


# One rebuild per stats type at a time; references also keep tasks from being garbage collected
_rebuild_tasks: dict[str, asyncio.Task] = {}


def _start_rebuild(key: str, rebuild, db) -> Response:
    """ Run a stats rebuild in the background and return immediately.
        If a rebuild for the same key is still running, it is left alone.
    """

    def _log_result(t: asyncio.Task):
        if not t.cancelled() and t.exception():
            logger.error(
                f"{key} stats rebuild failed: {t.exception()}",
                exc_info=t.exception()
            )

        else:
            logger.info(f"{key} stats rebuild finished")

    task = _rebuild_tasks.get(key)
    if task is None or task.done():
        task = asyncio.create_task(rebuild(db))
        _rebuild_tasks[key] = task
        task.add_done_callback(_log_result)

    return Response(status_code=status.HTTP_202_ACCEPTED)


# #################################################################
#                         RUNNER STATUS
# #################################################################


@router.get(f"/api/{API_VERSION}/runner/status",
            tags=["runners"],
            response_model=list[Runner],
            status_code=status.HTTP_200_OK)
async def get_runners_status(request: Request):
    """ Get the status of all runners. """

    # Retrieve latest status from cache
    cache: dict[str, Runner] = getattr(
        request.app.state,
        RUNNER_STATUS_CACHE,
        {}
    )

    return list(cache.values())


@router.get(f"/api/{API_VERSION}/runner/status/{{name}}",
            tags=["runners"],
            response_model=Runner,
            status_code=status.HTTP_200_OK)
async def get_runners_status_by_name(request: Request, name: str):
    """ Get the status of a runner. """

    # Retrieve runner status from cache
    cache: dict[str, Runner] = getattr(
        request.app.state,
        RUNNER_STATUS_CACHE,
        {}
    )

    # Retrieve the runner by name from the cache
    runner: Runner | None = cache.get(name)

    if runner is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{name} not found"
        )

    return runner


@router.get(f"/api/{API_VERSION}/runner/time-range",
            tags=["runners"],
            response_model=dict,
            status_code=status.HTTP_200_OK)
async def get_runners_stats_time_range(request: Request):
    """ Get the timestamp range of the database. """

    db = request.app.state.mdb

    projection = {"queried_ts": 1, "_id": 0}

    earliest_record = await db.find_one(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_HISTORIC,
        {},
        sort=[("queried_ts", 1)],
        projection=projection
    )
    latest_record = await db.find_one(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_HISTORIC,
        {},
        sort=[("queried_ts", -1)],
        projection=projection
    )

    time_range = {
        "earliest": earliest_record["queried_ts"] if earliest_record else None,
        "latest": latest_record["queried_ts"] if latest_record else None
    }

    return time_range


@router.get(f"/api/{API_VERSION}/runner/distinct",
            tags=["runners"],
            response_model=list,
            status_code=status.HTTP_200_OK)
async def get_distinct_runners(request: Request):
    """ Get all distinct runners from database """

    db = request.app.state.mdb

    # Get all distinct runners from database
    runners = await db.distinct(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_HISTORIC,
        "name",
        {}
    )

    # Save back into database list
    await db.upsert_many(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_DISTINCT,
        "name",
        runners
    )

    return runners


@router.get(f"/api/{API_VERSION}/runner/designations",
            tags=["runners"],
            response_model=dict[str, str],
            status_code=status.HTTP_200_OK)
async def get_runners_designations(request: Request):
    """ Get the most recently recorded designation of each runner. """

    designations = cache_get("runners:designations")

    if designations is None:
        records = await request.app.state.mdb.aggregate(
            DB_NAME_RUNNERS,
            DB_COLLECTION_RUNNERS_STATS_HISTORIC,
            [
                {"$group": {
                    "_id": {"name": "$name", "designation": "$designation"},
                    "last": {"$max": "$queried_ts"}
                }},
                {"$sort": {"last": 1}},
                {"$group": {"_id": "$_id.name", "designation": {"$last": "$_id.designation"}}}
            ]
        )

        designations = {r["_id"]: r["designation"] or "-" for r in records}
        cache_set("runners:designations", designations)

    return designations


# #################################################################
#                          ONLINE STATS
# #################################################################


@router.post(f"/api/{API_VERSION}/runner/online-stats/calculate",
             tags=["runners"],
             status_code=status.HTTP_202_ACCEPTED)
async def calculate_runner_online_stats(request: Request):
    """ Rebuild the online/total counters from history in the background (backfill or repair).
        Counters are normally maintained incrementally as records are saved.
    """

    async def _rebuild_online_stats(db):
        stats = await db.aggregate(
            DB_NAME_RUNNERS,
            DB_COLLECTION_RUNNERS_STATS_HISTORIC,
            [
                {"$group": {
                    "_id": "$name",
                    "total": {"$sum": 1},
                    "online": {"$sum": {"$cond": [{"$eq": ["$status", "online"]}, 1, 0]}}
                }}
            ]
        )

        await db.upsert_each(
            DB_NAME_RUNNERS,
            DB_COLLECTION_RUNNERS_STATS_ONLINE,
            "name",
            [{"name": s["_id"], "total": s["total"], "online": s["online"]} for s in stats]
        )

    return _start_rebuild("online", _rebuild_online_stats, request.app.state.mdb)


@router.get(f"/api/{API_VERSION}/runner/online-stats",
            tags=["runners"],
            response_model=list,
            status_code=status.HTTP_200_OK)
async def get_runners_online_stats(request: Request):
    """ Get the online status of all runners. """

    db = request.app.state.mdb

    # Retrieve runner_online_stats from database
    runner_online_stats = await db.find(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_ONLINE,
        {}
    )

    return runner_online_stats


@router.get(f"/api/{API_VERSION}/runner/online-stats/{{name}}",
            tags=["runners"],
            response_model=dict,
            status_code=status.HTTP_200_OK)
async def get_runners_online_stats_by_name(request: Request, name: str):
    """ Get the online status of a runner. """

    db = request.app.state.mdb

    # Retrieve runner_online_stats from database
    runner_online_stats = await db.find_one(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_ONLINE,
        {"name": name}
    )

    return runner_online_stats


# #################################################################
#                          BUSY STATS
# #################################################################


@router.post(f"/api/{API_VERSION}/runner/busy-stats/calculate",
             tags=["runners"],
             status_code=status.HTTP_202_ACCEPTED)
async def calculate_runner_busy_stats(request: Request):
    """ Rebuild the busy/total counters from history in the background (backfill or repair).
        Counters are normally maintained incrementally as records are saved.
    """

    async def _rebuild_busy_stats(db):
        stats = await db.aggregate(
            DB_NAME_RUNNERS,
            DB_COLLECTION_RUNNERS_STATS_HISTORIC,
            [
                {"$group": {
                    "_id": "$name",
                    "total": {"$sum": 1},
                    "busy": {"$sum": {"$cond": [{"$eq": ["$busy", True]}, 1, 0]}}
                }}
            ]
        )

        await db.upsert_each(
            DB_NAME_RUNNERS,
            DB_COLLECTION_RUNNERS_STATS_BUSY,
            "name",
            [{"name": s["_id"], "total": s["total"], "busy": s["busy"]} for s in stats]
        )

    return _start_rebuild("busy", _rebuild_busy_stats, request.app.state.mdb)


@router.get(f"/api/{API_VERSION}/runner/busy-stats",
            tags=["runners"],
            response_model=list,
            status_code=status.HTTP_200_OK)
async def get_runners_busy_stats(request: Request):
    """ Get the busy status of all runner. """

    db = request.app.state.mdb

    # Retrieve runner_busy_stats from database
    runner_busy_stats = await db.find(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_BUSY,
        {}
    )

    return runner_busy_stats


@router.get(f"/api/{API_VERSION}/runner/busy-stats/{{name}}",
            tags=["runners"],
            response_model=dict,
            status_code=status.HTTP_200_OK)
async def get_runners_busy_stats_by_name(request: Request, name: str):
    """ Get the busy status of a runner. """

    db = request.app.state.mdb

    # Retrieve runner_busy_stats from database
    runner_busy_stats = await db.find_one(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_BUSY,
        {"name": name}
    )

    return runner_busy_stats


# #################################################################
#                          JOB STATS
# #################################################################


@router.post(f"/api/{API_VERSION}/runner/job-stats/calculate",
             tags=["runners"],
             status_code=status.HTTP_202_ACCEPTED)
async def calculate_runner_job_stats(request: Request):
    """ Rebuild the job/total counters from history in the background (backfill or repair).
        Counters are normally maintained incrementally as records are saved.
    """

    async def _rebuild_job_stats(db):
        """ Rebuild the job/total counters from history in the background (backfill or repair)."""

        # Classify each job
        is_idle_job = {"$eq": ["$_id.job", "-"]}
        is_reso_job = {"$gte": [{"$indexOfCP": [{"$ifNull": ["$_id.job", ""]}, "reserve_time"]}, 0]}

        # Collapse to distinct (name, job) pairs first so the per-record classification
        # runs once per distinct job, and the scan is served entirely by name_job_idx.
        stats = await db.aggregate(
            DB_NAME_RUNNERS,
            DB_COLLECTION_RUNNERS_STATS_HISTORIC,
            [
                {"$group": {"_id": {"name": "$name", "job": "$job"}, "n": {"$sum": 1}}},
                {"$group": {
                    "_id": "$_id.name",
                    "total": {"$sum": "$n"},
                    "idle": {"$sum": {"$cond": [is_idle_job, "$n", 0]}},
                    "reso": {"$sum": {"$cond": [{"$and": [{"$not": [is_idle_job]}, is_reso_job]}, "$n", 0]}},
                    "test": {"$sum": {"$cond": [{"$or": [is_idle_job, is_reso_job]}, 0, "$n"]}}
                }}
            ]
        )

        await db.upsert_each(
            DB_NAME_RUNNERS,
            DB_COLLECTION_RUNNERS_STATS_JOB,
            "name",
            [
                {
                    "name": stat["_id"],
                    "total": stat["total"],
                    "idle": stat["idle"],
                    "reso": stat["reso"],
                    "test": stat["test"]
                }
                for stat in stats
            ]
        )

    return _start_rebuild("job", _rebuild_job_stats, request.app.state.mdb)


@router.get(f"/api/{API_VERSION}/runner/job-stats",
            tags=["runners"],
            response_model=list,
            status_code=status.HTTP_200_OK)
async def get_runners_job_stats(request: Request):
    """ Get the job stats of all runner. """

    db = request.app.state.mdb

    # Retrieve runner_busy_stats from database
    runner_job_stats = await db.find(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_JOB,
        {}
    )

    return runner_job_stats


@router.get(f"/api/{API_VERSION}/runner/job-stats/{{name}}",
            tags=["runners"],
            response_model=dict,
            status_code=status.HTTP_200_OK)
async def get_runners_job_stats_by_name(request: Request, name: str):
    """ Get the job stats of a runner. """

    db = request.app.state.mdb

    # Retrieve runner_job_stats from database
    runner_job_stats = await db.find_one(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_JOB,
        {"name": name}
    )

    return runner_job_stats


# #################################################################
#                          Utilization STATS
# #################################################################


@router.post(f"/api/{API_VERSION}/runner/utilization-stats/calculate",
             tags=["runners"],
             status_code=status.HTTP_202_ACCEPTED)
async def calculate_runners_utilization_stats(request: Request):
    """ Rebuild the utilization by designation counters from history in the background (backfill or repair).
        Counters are normally maintained incrementally as records are saved.
        Sums each runner's reso/test/idle job counters (job stats) per designation.
    """

    async def _rebuild_utilization_stats(db):
        runner_designations = await db.aggregate(
            DB_NAME_RUNNERS,
            DB_COLLECTION_RUNNERS_STATS_HISTORIC,
            [
                {"$group": {
                    "_id": {"name": "$name", "designation": "$designation"},
                    "last": {"$max": "$queried_ts"}
                }},
                {"$sort": {"last": 1}},
                {"$group": {"_id": "$_id.name", "designation": {"$last": "$_id.designation"}}}
            ]
        )
        designations = {r["_id"]: r["designation"] or "-" for r in runner_designations}

        job_stats = await db.find(DB_NAME_RUNNERS, DB_COLLECTION_RUNNERS_STATS_JOB, {})

        totals: dict[str, dict] = {}
        for stat in job_stats:
            designation = designations.get(stat["name"], "-")
            entry = totals.setdefault(
                designation,
                {"designation": designation, "total": 0, "reso": 0, "test": 0, "idle": 0}
            )
            for field in ("total", "reso", "test", "idle"):
                entry[field] += stat.get(field, 0)

        await db.upsert_each(
            DB_NAME_RUNNERS,
            DB_COLLECTION_RUNNERS_STATS_UTILIZATION,
            "designation",
            list(totals.values())
        )

    return _start_rebuild("utilization", _rebuild_utilization_stats, request.app.state.mdb)


@router.get(f"/api/{API_VERSION}/runner/utilization-stats",
            tags=["runners"],
            response_model=list,
            status_code=status.HTTP_200_OK)
async def get_runners_utilization_stats(request: Request):
    """ Get the utilization stats of all runner. """

    db = request.app.state.mdb

    # Retrieve runner_busy_stats from database
    runner_utilization_stats = await db.find(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_UTILIZATION,
        {}
    )

    return runner_utilization_stats


@router.get(f"/api/{API_VERSION}/runner/utilization-stats/{{designation}}",
            tags=["runners"],
            response_model=dict,
            status_code=status.HTTP_200_OK)
async def get_runners_utilization_stats_by_designation(request: Request, designation: str):
    """ Get the utilization stats of a runner. """

    db = request.app.state.mdb

    # Retrieve runner_utilization_stats from database
    runner_utilization_stats = await db.find_one(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_UTILIZATION,
        {"designation": designation}
    )

    return runner_utilization_stats


# #################################################################
#                          Historic STATS
# #################################################################


@router.get(f"/api/{API_VERSION}/runner/history/{{name}}",
            tags=["runners"],
            response_model=list,
            status_code=status.HTTP_200_OK)
async def get_runners_stats_history(request: Request, name: str):
    """ Get the status history of runners """
    # TODO:
    return []
