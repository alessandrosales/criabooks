"""Job use cases for the API (enqueue, inspect, pause, resume, cancel)."""

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from pydantic import ValidationError as PydanticValidationError

from book_studio.generation.application.handlers import HandlerInfo, HandlerRegistry
from book_studio.generation.domain.job import Job, JobStatus
from book_studio.generation.domain.ports import JobStore
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import ConflictError, InvalidInputError, Issue, NotFoundError
from book_studio.shared.ids import WorkspaceId, new_id

__all__ = ["Job", "JobService", "JobStatus"]

_MAX_RETRIES = 5


class JobService:
    def __init__(self, store: JobStore, handlers: HandlerRegistry) -> None:
        self._store = store
        self._handlers = handlers

    def handler_types(self) -> list[HandlerInfo]:
        return self._handlers.info()

    def enqueue(
        self,
        workspace_id: WorkspaceId,
        job_type: str,
        payload: Mapping[str, Any],
        publication_id: str | None = None,
    ) -> Job:
        handler = self._handlers.get(job_type)
        if handler is None:
            raise InvalidInputError(f"Tipo de job desconhecido: {job_type}")
        try:
            normalized = handler.payload_schema.model_validate(dict(payload))
        except PydanticValidationError as exc:
            raise InvalidInputError(
                "Payload inválido",
                [Issue(str(e["type"]), str(e["msg"]), tuple(e["loc"])) for e in exc.errors()],
            ) from exc
        now = utcnow()
        job = Job(
            id=new_id(),
            workspace_id=workspace_id,
            publication_id=publication_id,
            type=job_type,
            payload=normalized.model_dump(mode="json"),
            status=JobStatus.QUEUED,
            created_at=now,
            updated_at=now,
        )
        self._store.add(job)
        return job

    def get(self, workspace_id: WorkspaceId, job_id: str) -> Job:
        job = self._store.get(workspace_id, job_id)
        if job is None:
            raise NotFoundError("Job não encontrado")
        return job

    def list_jobs(
        self,
        workspace_id: WorkspaceId,
        publication_id: str | None = None,
        statuses: Sequence[JobStatus] | None = None,
    ) -> list[Job]:
        return self._store.query(workspace_id, publication_id, statuses)

    def changed_since(
        self, workspace_id: WorkspaceId, since: datetime, publication_id: str | None = None
    ) -> list[Job]:
        return self._store.changed_since(workspace_id, since, publication_id)

    def pause(self, workspace_id: WorkspaceId, job_id: str) -> Job:
        return self._transition(workspace_id, job_id, lambda j, now: j.request_pause(now))

    def resume(self, workspace_id: WorkspaceId, job_id: str) -> Job:
        return self._transition(workspace_id, job_id, lambda j, now: j.resume(now))

    def cancel(self, workspace_id: WorkspaceId, job_id: str) -> Job:
        return self._transition(workspace_id, job_id, lambda j, now: j.request_cancel(now))

    def cancel_for_publication(self, workspace_id: WorkspaceId, publication_id: str) -> int:
        return self._store.cancel_for_publication(workspace_id, publication_id, utcnow())

    def _transition(self, workspace_id: WorkspaceId, job_id: str, change: Any) -> Job:
        # The worker writes progress concurrently; retry on a lost optimistic race.
        for _ in range(_MAX_RETRIES):
            job = self.get(workspace_id, job_id)
            updated: Job = change(job, utcnow())
            if self._store.save(updated, expected_version=job.version):
                return updated
        raise ConflictError("O job mudou durante a operação; tente de novo")
