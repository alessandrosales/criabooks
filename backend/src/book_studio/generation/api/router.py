import json
from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from typing import Any

import anyio
from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field
from sse_starlette import EventSourceResponse, ServerSentEvent

from book_studio.generation.application.service import Job, JobService, JobStatus
from book_studio.shared.clock import utcnow
from book_studio.shared.ids import WorkspaceId
from book_studio.web.deps import JobsDep, RuntimeDep, WorkspaceDep
from book_studio.web.errors import ERROR_RESPONSES

router = APIRouter(prefix="/jobs", tags=["jobs"], responses=ERROR_RESPONSES)

# Rows updated in the same instant as the cursor are re-read; versions dedupe them.
_CURSOR_OVERLAP = timedelta(seconds=1)


class JobOut(BaseModel):
    id: str
    publication_id: str | None
    type: str
    status: JobStatus
    progress: float
    message: str
    error: str | None
    result: dict[str, Any] | None
    payload: dict[str, Any] = Field(default_factory=dict)
    focus: str | None = None
    progress_detail: dict[str, Any] | None = None
    attempts: int
    pause_requested: bool
    cancel_requested: bool
    version: int
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None
    finished_at: datetime | None

    @classmethod
    def of(cls, j: Job) -> "JobOut":
        return cls(
            id=j.id,
            publication_id=j.publication_id,
            type=j.type,
            status=j.status,
            progress=j.progress,
            message=j.message,
            error=j.error,
            result=j.result,
            payload=j.payload,
            focus=j.state.get("focus") if not j.status.is_terminal else None,
            progress_detail=j.state.get("progress") if not j.status.is_terminal else None,
            attempts=j.attempts,
            pause_requested=j.pause_requested,
            cancel_requested=j.cancel_requested,
            version=j.version,
            created_at=j.created_at,
            updated_at=j.updated_at,
            started_at=j.started_at,
            finished_at=j.finished_at,
        )


class JobTypeOut(BaseModel):
    type: str
    description: str
    payload_schema: dict[str, Any]


class EnqueueIn(BaseModel):
    type: str = Field(min_length=1, max_length=100)
    payload: dict[str, Any] = Field(default_factory=dict)
    publication_id: str | None = None


@router.get("/types", response_model=list[JobTypeOut], operation_id="listJobTypes")
def list_job_types(jobs: JobsDep) -> list[JobTypeOut]:
    return [
        JobTypeOut(type=i.type, description=i.description, payload_schema=i.payload_schema)
        for i in jobs.handler_types()
    ]


@router.get("", response_model=list[JobOut], operation_id="listJobs")
def list_jobs(
    ws: WorkspaceDep,
    jobs: JobsDep,
    publication_id: str | None = None,
    status: list[JobStatus] | None = Query(default=None),
) -> list[JobOut]:
    return [JobOut.of(j) for j in jobs.list_jobs(ws, publication_id, status)]


@router.post("", response_model=JobOut, status_code=201, operation_id="enqueueJob")
def enqueue_job(body: EnqueueIn, ws: WorkspaceDep, jobs: JobsDep) -> JobOut:
    return JobOut.of(jobs.enqueue(ws, body.type, body.payload, body.publication_id))


@router.get("/events", operation_id="streamJobEvents", response_class=EventSourceResponse)
async def stream_job_events(
    request: Request,
    ws: WorkspaceDep,
    runtime: RuntimeDep,
    publication_id: str | None = None,
) -> EventSourceResponse:
    """Server-Sent Events: one ``job`` event (JSON ``JobOut``) per job change."""
    jobs = runtime.job_service()
    poll = runtime.settings.sse_poll_seconds
    return EventSourceResponse(_job_events(request, jobs, ws, publication_id, poll), ping=15)


async def _job_events(
    request: Request,
    jobs: JobService,
    ws: WorkspaceId,
    publication_id: str | None,
    poll_seconds: float,
) -> AsyncIterator[ServerSentEvent]:
    cursor = utcnow()
    seen: dict[str, int] = {}
    while not await request.is_disconnected():
        since = cursor - _CURSOR_OVERLAP
        changed = await anyio.to_thread.run_sync(jobs.changed_since, ws, since, publication_id)
        for job in changed:
            if seen.get(job.id) == job.version:
                continue
            seen[job.id] = job.version
            cursor = max(cursor, job.updated_at)
            yield ServerSentEvent(
                event="job",
                id=f"{job.id}:{job.version}",
                data=json.dumps(JobOut.of(job).model_dump(mode="json")),
            )
        await anyio.sleep(poll_seconds)


@router.get("/{job_id}", response_model=JobOut, operation_id="getJob")
def get_job(job_id: str, ws: WorkspaceDep, jobs: JobsDep) -> JobOut:
    return JobOut.of(jobs.get(ws, job_id))


@router.post("/{job_id}/pause", response_model=JobOut, operation_id="pauseJob")
def pause_job(job_id: str, ws: WorkspaceDep, jobs: JobsDep) -> JobOut:
    return JobOut.of(jobs.pause(ws, job_id))


@router.post("/{job_id}/resume", response_model=JobOut, operation_id="resumeJob")
def resume_job(job_id: str, ws: WorkspaceDep, jobs: JobsDep) -> JobOut:
    return JobOut.of(jobs.resume(ws, job_id))


@router.post("/{job_id}/cancel", response_model=JobOut, operation_id="cancelJob")
def cancel_job(job_id: str, ws: WorkspaceDep, jobs: JobsDep) -> JobOut:
    return JobOut.of(jobs.cancel(ws, job_id))
