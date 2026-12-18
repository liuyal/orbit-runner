# ================================================================
# Orbit API
# Description: FastAPI backend for the Orbit application.
# Author: Jerry
# License: MIT
# ================================================================

# routes/runner.py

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
)
from backend.models.runner import Runner

router = APIRouter()

logger = logging.getLogger(__name__)

DB_NAME_RUNNERS = DB_NAME_RUNNERS.name
DB_COLLECTION_RUNNERS_STATS_HISTORIC = DB_COLLECTION_RUNNERS_STATS_HISTORIC.name
DB_COLLECTION_RUNNERS_STATS_DISTINCT = DB_COLLECTION_RUNNERS_STATS_DISTINCT.name
DB_COLLECTION_RUNNERS_STATS_ONLINE = DB_COLLECTION_RUNNERS_STATS_ONLINE.name


@router.get(f"/api/{API_VERSION}/runners/status",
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


@router.get(f"/api/{API_VERSION}/runners/status/{{name}}",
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


@router.get(f"/api/{API_VERSION}/runners/distinct",
            tags=["runners"],
            response_model=list,
            status_code=status.HTTP_200_OK)
async def get_distinct_runners(request: Request):
    """ Get all distinct runners from db and write back into collection. """

    db = request.app.state.mdb

    # Get all distinct runners from database
    runners = await db.distinct(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_HISTORIC,
        "name",
        {}
    )

    # Save back into db list
    await db.upsert_many(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_DISTINCT,
        "name",
        runners
    )

    return runners


# @router.get(f"/api/{API_VERSION}/runners/history/{{name}}",
#             tags=["runners"],
#             response_model=list,
#             status_code=status.HTTP_200_OK)
# async def get_runners_status_history(request: Request, name: str):
#     """ Get the status history of runners """
#     # TODO:
#     return []


@router.get(f"/api/{API_VERSION}/runners/online-status/{{name}}",
            tags=["runners"],
            response_model=list,
            status_code=status.HTTP_200_OK)
async def get_runners_online_status_by_name(request: Request, name: str):
    """ Get the online status of a runner. """

    db = request.app.state.mdb

    # Retrieve runner_online_stats from database
    runner_online_stats = await db.find(
        DB_NAME_RUNNERS,
        DB_COLLECTION_RUNNERS_STATS_ONLINE,
        {"name": name}
    )

    return runner_online_stats


@router.post(f"/api/{API_VERSION}/runners/online-stats/calculate",
             tags=["runners"],
             status_code=status.HTTP_204_NO_CONTENT)
async def calculate_runner_online_stats(request: Request):
    """ Calculate the online stats of all runners. """

    db = request.app.state.mdb

    # Single pass: online/total counts per runner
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

    # for stat in stats:
    #     print(stat["_id"], stat["online"], stat["total"])

    return Response(status_code=status.HTTP_204_NO_CONTENT)

# @router.get(f"/api/{API_VERSION}/runners/busy-status/{{name}}",
#             tags=["runners"],
#             response_model=list,
#             status_code=status.HTTP_200_OK)
# async def get_runners_busy_status_by_name(request: Request, name: str):
#     """ Get the busy status of a runner. """
