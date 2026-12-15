# ================================================================
# Orbit API
# Description: FastAPI backend for the Orbit application.
# Author: Jerry
# License: MIT
# ================================================================

# model/runner.py

from pydantic import BaseModel, ConfigDict


class Runner(BaseModel):
    _id: int
    id: int
    name: str
    os: str
    status: str
    busy: bool
    labels: list
    queried_ts: int
    designation: str
    job: str
    job_url: str
    job_trigger_user: str
    model_config = ConfigDict(extra="ignore")
