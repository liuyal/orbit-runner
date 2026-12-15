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
    status
)

from backend.app.app_def import (
    API_VERSION,
    RUNNER_STATUS_CACHE
)
from backend.models.runner import Runner

router = APIRouter()

logger = logging.getLogger(__name__)


@router.get(f"/api/{API_VERSION}/runners/status",
            tags=["runners"],
            response_model=list[Runner],
            status_code=status.HTTP_200_OK)
async def get_runners_status(request: Request):
    """ Get the status of all runners. """

    # Retrieve status from cache (dict keyed by name), return as list
    cache: dict[str, Runner] = getattr(request.app.state, RUNNER_STATUS_CACHE, {})

    return list(cache.values())


@router.get(f"/api/{API_VERSION}/runners/status/{{name}}",
            tags=["runners"],
            response_model=Runner,
            status_code=status.HTTP_200_OK)
async def get_runners_status_by_name(request: Request, name: str):
    """ Get the status of a runner. """

    # Retrieve runner from cache via dict lookup
    cache: dict[str, Runner] = getattr(request.app.state, RUNNER_STATUS_CACHE, {})
    runner: Runner | None = cache.get(name)

    if runner is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{name} not found"
        )

    return runner


@router.get(f"/api/{API_VERSION}/runners/history/{{name}}",
            tags=["runners"],
            response_model=Runner,
            status_code=status.HTTP_200_OK)
async def get_runners_status_history(request: Request, name: str):
    """ Get the status history of runners """
