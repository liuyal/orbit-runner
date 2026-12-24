# ================================================================
# Orbit API
# Description: FastAPI backend for the Orbit application.
# Author: Jerry
# License: MIT
# ================================================================

import asyncio
import copy
import logging
import random
import time

import fastapi
import requests

from backend.app.app_def import (
    GITHUB_API_URL,
    GITHUB_OWNER,
    GITHUB_TOKEN,
    GITHUB_REPOSITORY,
    DB_NAME_RUNNERS,
    DB_COLLECTION_RUNNERS_STATS_HISTORIC,
    DB_COLLECTION_RUNNERS_STATS_ONLINE,
    DB_COLLECTION_RUNNERS_STATS_BUSY,
    DB_COLLECTION_RUNNERS_STATS_JOB,
    DB_COLLECTION_RUNNERS_STATS_UTILIZATION,
    API_QUERY_INTERVAL
)
from backend.db.mongodb import MongoClient
from backend.models.runner import Runner


def query_github_runners(repo: str):
    """ get Github runners info """

    # Get all self-hosted runners for the repository
    resp = requests.get(url=f"{GITHUB_API_URL}/repos/{GITHUB_OWNER}/{repo}/actions/runners",
                        headers={'Authorization': f'bearer {GITHUB_TOKEN}'},
                        params={"per_page": 100})

    # Check for request success
    if resp.status_code != 200:
        logging.debug(resp.content)
        return []

    return resp.json()["runners"]


def query_github_jobs(repo: str):
    """ get workflow in_progress jobs """

    # Define parameters to filter for in_progress workflow runs
    params = {"per_page": 100, "status": "in_progress"}

    # Get all in_progress workflow runs
    resp = requests.get(
        url=f"{GITHUB_API_URL}/repos/{GITHUB_OWNER}/{repo}/actions/runs",
        headers={'Authorization': f'bearer {GITHUB_TOKEN}'},
        params=params
    )

    # Check for request success
    if resp.status_code != 200:
        logging.debug(resp.content)
        return []

    jobs = resp.json()["workflow_runs"]
    running_jobs = []
    for job in jobs:
        resp = requests.get(
            url=job["jobs_url"],
            headers={'Authorization': f'bearer {GITHUB_TOKEN}'},
            params=params
        )

        if resp.status_code != 200:
            logging.debug(resp.content)

        # Append job info to each job item
        data = resp.json()["jobs"]
        for item in data:
            item.update(job)

        running_jobs += data

    return running_jobs


def generate_mock_runner_status(count: int = 25):
    """ generate mock runner status without querying GitHub """

    ts = int(time.time())
    runners = []
    for i in range(1, count + 1):
        designation = random.choice(["A", "B", "C"])
        job_type = random.choice(["reserve_time", "test", "build", "-"])
        if job_type == "-":
            job_yml = "-"
        else:
            job_yml = f".github/workflows/{job_type}.yml"

        runner = {
            "id": i,
            "name": f"mock-runner-{i:02d}",
            "os": "Linux",
            "status": random.choice(["online", "offline"]),
            "busy": random.random() < 0.5,
            "labels": [
                {"id": 1000 + i, "name": "self-hosted", "type": "read-only"},
                {"id": 2000 + i, "name": f"type:{designation}", "type": "custom"},
            ],
            "queried_ts": ts,
            "designation": designation,
            "job": "-",
            "job_url": "-",
            "job_trigger_user": "-",
        }

        if runner["busy"]:
            runner["job"] = job_yml
            runner["job_url"] = f"https://github.com/mock-owner/mock-repo/actions/runs/{i}"
            runner["job_trigger_user"] = "mock-user"

        runners.append(runner)

    return runners


def fetch_runner_status(mock: bool = False):
    """ fetch runner status from GitHub, or mock data if mock is True """

    if mock:
        return generate_mock_runner_status()

    try:
        # Get runner status from GitHub APIs
        logging.debug(f"Getting runner status...")

        runners = []
        jobs = []
        ts = time.time()
        for repo in GITHUB_REPOSITORY:
            runners += query_github_runners(repo)
            jobs += query_github_jobs(repo)

        logging.debug(
            f"Runner status query completed in "
            f"{round(time.time() - ts, 2)} seconds. "
            f"Total: {len(runners)} runners, {len(jobs)} jobs"
        )

        # Process runner data
        for runner in runners:
            # Add info fields
            runner["queried_ts"] = int(ts)

            # Set additional job fields
            runner["job"] = "-"
            runner["job_url"] = "-"
            runner["job_trigger_user"] = "-"

            # Get runner designation from labels
            runner["designation"] = "-"
            runner_labels = runner.get("labels", [])
            for item in runner_labels:
                if "type:" in item["name"]:
                    runner["designation"] = item["name"].split(":")[-1]
                    break

            if runner["busy"]:
                # Runner is currently running a job
                # Find the job assigned to this runner
                for job in jobs:
                    if job['runner_id'] == runner['id']:
                        runner["job"] = job["path"]
                        runner["job_url"] = job["html_url"]
                        runner["job_trigger_user"] = job["triggering_actor"]["login"]
                        break

        return runners

    except Exception as err:
        logging.warning(f"Exception occurred {err}", exc_info=True)
        return []


async def save_runner_status(app: fastapi.applications.FastAPI,
                             mdb: MongoClient,
                             interval: int = API_QUERY_INTERVAL,
                             mock: bool = False):
    """ save runner status to MongoDB - runs periodically in background """

    while True:
        try:
            # Fetch runner status from GitHub (or mock data)
            status = fetch_runner_status(mock=mock)

            # Save status to app state cache as dict keyed by runner name
            app.state.runners_status_cache = {r["name"]: copy.deepcopy(r) for r in status}

            # Save runner status to historic and current collections
            for item in status:
                data = Runner(**item).model_dump()
                await mdb.create(
                    DB_NAME_RUNNERS.name,
                    DB_COLLECTION_RUNNERS_STATS_HISTORIC.name,
                    data
                )

                # Keep running online/total counters so stats never need a history scan
                await mdb.increment(
                    DB_NAME_RUNNERS.name,
                    DB_COLLECTION_RUNNERS_STATS_ONLINE.name,
                    {"name": data["name"]},
                    {"total": 1, "online": 1 if data.get("status") == "online" else 0}
                )

                # Keep running busy/total counters so stats never need a history scan
                await mdb.increment(
                    DB_NAME_RUNNERS.name,
                    DB_COLLECTION_RUNNERS_STATS_BUSY.name,
                    {"name": data["name"]},
                    {"total": 1, "busy": 1 if data.get("busy") == True else 0}
                )

                # Keep running idle/reso/test counters (same classification as job-stats/calculate)
                job = data.get("job") or ""
                is_idle = job == "-"
                is_reso = not is_idle and "reserve_time" in job
                await mdb.increment(
                    DB_NAME_RUNNERS.name,
                    DB_COLLECTION_RUNNERS_STATS_JOB.name,
                    {"name": data["name"]},
                    {
                        "total": 1,
                        "idle": 1 if is_idle else 0,
                        "reso": 1 if is_reso else 0,
                        "test": 0 if (is_idle or is_reso) else 1
                    }
                )

                # Keep running designation counters so stats never need a history scan
                await mdb.increment(
                    DB_NAME_RUNNERS.name,
                    DB_COLLECTION_RUNNERS_STATS_UTILIZATION.name,
                    {"designation": data.get("designation") or "-"},
                    {
                        "total": 1,
                        "idle": 1 if is_idle else 0,
                        "reso": 1 if is_reso else 0,
                        "test": 0 if (is_idle or is_reso) else 1
                    }
                )

        except Exception as e:
            logging.error(f"Error saving runner status: {e}", exc_info=True)

        # Use asyncio.sleep instead of time.sleep to not block event loop
        await asyncio.sleep(interval)
