"""Persistent background job and its state machine (ADR-0011).

queued ──claim──▶ running ──▶ succeeded | failed
  │  ▲               │ pause requested → paused (at the next checkpoint)
  │  └──resume───── paused
  └──cancel──▶ cancelled ◀── cancel requested (running, at the next checkpoint)
"""

from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import StrEnum
from typing import Any

from book_studio.shared.errors import ConflictError
from book_studio.shared.ids import WorkspaceId


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @property
    def is_terminal(self) -> bool:
        return self in {JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELLED}


@dataclass(frozen=True, slots=True)
class Job:
    id: str
    workspace_id: WorkspaceId
    publication_id: str | None
    type: str
    payload: dict[str, Any]
    status: JobStatus
    created_at: datetime
    updated_at: datetime
    version: int = 1
    progress: float = 0.0
    message: str = ""
    # Handler-owned checkpoint data, so a paused or interrupted job resumes where it stopped.
    state: dict[str, Any] = field(default_factory=dict)
    result: dict[str, Any] | None = None
    error: str | None = None
    attempts: int = 0
    pause_requested: bool = False
    cancel_requested: bool = False
    worker_id: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    heartbeat_at: datetime | None = None

    def _touch(self, now: datetime, **changes: Any) -> "Job":
        return replace(self, updated_at=now, version=self.version + 1, **changes)

    def request_pause(self, now: datetime) -> "Job":
        if self.status is JobStatus.QUEUED:
            return self._touch(now, status=JobStatus.PAUSED)
        if self.status is JobStatus.RUNNING:
            return self._touch(now, pause_requested=True)
        raise ConflictError(f"Não é possível pausar um job {self.status.value}")

    def resume(self, now: datetime) -> "Job":
        if self.status is JobStatus.PAUSED:
            return self._touch(now, status=JobStatus.QUEUED, pause_requested=False)
        if self.status is JobStatus.RUNNING and self.pause_requested:
            return self._touch(now, pause_requested=False)
        raise ConflictError(f"Não é possível continuar um job {self.status.value}")

    def request_cancel(self, now: datetime) -> "Job":
        if self.status in {JobStatus.QUEUED, JobStatus.PAUSED}:
            return self._touch(now, status=JobStatus.CANCELLED, finished_at=now)
        if self.status is JobStatus.RUNNING:
            return self._touch(now, cancel_requested=True)
        raise ConflictError(f"Não é possível cancelar um job {self.status.value}")
