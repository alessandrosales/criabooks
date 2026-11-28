"""SQL job store. Claims are atomic (UPDATE ... WHERE status='queued'), writes are versioned."""

from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session, sessionmaker

from book_studio.generation.domain.job import Job, JobStatus
from book_studio.generation.domain.ports import ControlFlags
from book_studio.generation.infrastructure.orm import JobRow
from book_studio.shared.ids import WorkspaceId

_MESSAGE_MAX = 500


def _job(row: JobRow) -> Job:
    return Job(
        id=row.id,
        workspace_id=WorkspaceId(row.workspace_id),
        publication_id=row.publication_id,
        type=row.type,
        payload=dict(row.payload),
        status=JobStatus(row.status),
        created_at=row.created_at,
        updated_at=row.updated_at,
        version=row.version,
        progress=row.progress,
        message=row.message,
        state=dict(row.state or {}),
        result=row.result,
        error=row.error,
        attempts=row.attempts,
        pause_requested=row.pause_requested,
        cancel_requested=row.cancel_requested,
        worker_id=row.worker_id,
        started_at=row.started_at,
        finished_at=row.finished_at,
        heartbeat_at=row.heartbeat_at,
    )


def _mutable(job: Job) -> dict[str, Any]:
    return {
        "status": job.status.value,
        "version": job.version,
        "progress": job.progress,
        "message": job.message[:_MESSAGE_MAX],
        "state": job.state,
        "result": job.result,
        "error": job.error,
        "pause_requested": job.pause_requested,
        "cancel_requested": job.cancel_requested,
        "updated_at": job.updated_at,
        "finished_at": job.finished_at,
    }


class SqlJobStore:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._sessions = sessions

    def add(self, job: Job) -> None:
        with self._sessions.begin() as s:
            s.add(
                JobRow(
                    id=job.id,
                    workspace_id=job.workspace_id,
                    publication_id=job.publication_id,
                    type=job.type,
                    payload=job.payload,
                    created_at=job.created_at,
                    attempts=job.attempts,
                    **_mutable(job),
                )
            )

    def get(self, workspace_id: WorkspaceId, job_id: str) -> Job | None:
        with self._sessions() as s:
            row = s.get(JobRow, job_id)
            return _job(row) if row is not None and row.workspace_id == workspace_id else None

    def save(self, job: Job, expected_version: int) -> bool:
        with self._sessions.begin() as s:
            res = s.execute(
                update(JobRow)
                .where(JobRow.id == job.id, JobRow.version == expected_version)
                .values(**_mutable(job))
            )
            return bool(res.rowcount)  # type: ignore[attr-defined]

    def query(
        self,
        workspace_id: WorkspaceId,
        publication_id: str | None = None,
        statuses: Sequence[JobStatus] | None = None,
        limit: int = 100,
    ) -> list[Job]:
        q = select(JobRow).where(JobRow.workspace_id == workspace_id)
        if publication_id is not None:
            q = q.where(JobRow.publication_id == publication_id)
        if statuses:
            q = q.where(JobRow.status.in_([st.value for st in statuses]))
        with self._sessions() as s:
            rows = s.scalars(q.order_by(JobRow.created_at.desc()).limit(limit))
            return [_job(r) for r in rows]

    def changed_since(
        self, workspace_id: WorkspaceId, since: datetime, publication_id: str | None = None
    ) -> list[Job]:
        q = select(JobRow).where(JobRow.workspace_id == workspace_id, JobRow.updated_at >= since)
        if publication_id is not None:
            q = q.where(JobRow.publication_id == publication_id)
        with self._sessions() as s:
            return [_job(r) for r in s.scalars(q.order_by(JobRow.updated_at))]

    def claim_next(self, worker_id: str, now: datetime) -> Job | None:
        with self._sessions.begin() as s:
            candidate = s.scalar(
                select(JobRow.id)
                .where(JobRow.status == JobStatus.QUEUED.value)
                .order_by(JobRow.created_at)
                .limit(1)
            )
            if candidate is None:
                return None
            res = s.execute(
                update(JobRow)
                .where(JobRow.id == candidate, JobRow.status == JobStatus.QUEUED.value)
                .values(
                    status=JobStatus.RUNNING.value,
                    worker_id=worker_id,
                    attempts=JobRow.attempts + 1,
                    started_at=func.coalesce(JobRow.started_at, now),
                    heartbeat_at=now,
                    updated_at=now,
                    version=JobRow.version + 1,
                )
            )
            if not res.rowcount:  # type: ignore[attr-defined]
                return None  # another worker won the race
            row = s.get(JobRow, candidate, populate_existing=True)
            return _job(row) if row is not None else None

    def report(
        self, job_id: str, now: datetime, progress: float, message: str, state: dict[str, Any]
    ) -> ControlFlags:
        with self._sessions.begin() as s:
            s.execute(
                update(JobRow)
                .where(JobRow.id == job_id)
                .values(
                    progress=progress,
                    message=message[:_MESSAGE_MAX],
                    state=state,
                    heartbeat_at=now,
                    updated_at=now,
                    version=JobRow.version + 1,
                )
            )
            row = s.get(JobRow, job_id, populate_existing=True)
            if row is None:
                return ControlFlags(pause_requested=False, cancel_requested=True)
            return ControlFlags(row.pause_requested, row.cancel_requested)

    def control_flags(self, job_id: str) -> ControlFlags:
        with self._sessions() as s:
            row = s.get(JobRow, job_id)
            if row is None:
                return ControlFlags(pause_requested=False, cancel_requested=True)
            return ControlFlags(row.pause_requested, row.cancel_requested)

    def finish(
        self,
        job_id: str,
        now: datetime,
        status: JobStatus,
        *,
        result: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:
        values: dict[str, Any] = {
            "status": status.value,
            "worker_id": None,
            "pause_requested": False,
            "updated_at": now,
            "version": JobRow.version + 1,
        }
        if status.is_terminal:
            values |= {"finished_at": now, "cancel_requested": False}
        if status is JobStatus.SUCCEEDED:
            values |= {"progress": 1.0, "result": result, "error": None}
        if error is not None:
            values["error"] = error
        with self._sessions.begin() as s:
            s.execute(update(JobRow).where(JobRow.id == job_id).values(**values))

    def requeue_stale(self, older_than: datetime, now: datetime) -> int:
        with self._sessions.begin() as s:
            res = s.execute(
                update(JobRow)
                .where(
                    JobRow.status == JobStatus.RUNNING.value,
                    or_(JobRow.heartbeat_at.is_(None), JobRow.heartbeat_at < older_than),
                )
                .values(
                    status=JobStatus.QUEUED.value,
                    worker_id=None,
                    updated_at=now,
                    version=JobRow.version + 1,
                )
            )
            return int(res.rowcount)  # type: ignore[attr-defined]

    def cancel_for_publication(
        self, workspace_id: WorkspaceId, publication_id: str, now: datetime
    ) -> int:
        scope = (JobRow.workspace_id == workspace_id, JobRow.publication_id == publication_id)
        bump = {"updated_at": now, "version": JobRow.version + 1}
        with self._sessions.begin() as s:
            idle = s.execute(
                update(JobRow)
                .where(
                    *scope,
                    JobRow.status.in_([JobStatus.QUEUED.value, JobStatus.PAUSED.value]),
                )
                .values(status=JobStatus.CANCELLED.value, finished_at=now, **bump)
            )
            running = s.execute(
                update(JobRow)
                .where(*scope, JobRow.status == JobStatus.RUNNING.value)
                .values(cancel_requested=True, **bump)
            )
            return int(idle.rowcount) + int(running.rowcount)  # type: ignore[attr-defined]
