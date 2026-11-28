"""Generation ports (ADR-0008, ADR-0011). Adapters live in ``infrastructure``."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol

from book_studio.generation.domain.job import Job, JobStatus
from book_studio.shared.ids import WorkspaceId
from book_studio.shared.provenance import Provenance


@dataclass(frozen=True, slots=True)
class ImageRequest:
    prompt: str
    width: int
    height: int
    reference_blob_keys: tuple[str, ...] = field(default_factory=tuple)
    seed: int | None = None


@dataclass(frozen=True, slots=True)
class TextRequest:
    prompt: str
    json_schema: dict[str, object] | None = None


class ImageGenerator(Protocol):
    name: str

    def generate(self, request: ImageRequest) -> tuple[bytes, Provenance]: ...


class TextGenerator(Protocol):
    name: str

    def complete(self, request: TextRequest) -> tuple[str, Provenance]: ...


@dataclass(frozen=True, slots=True)
class ControlFlags:
    pause_requested: bool
    cancel_requested: bool


class JobStore(Protocol):
    """Job persistence. Every method is its own transaction: API and worker share it."""

    def add(self, job: Job) -> None: ...

    def get(self, workspace_id: WorkspaceId, job_id: str) -> Job | None: ...

    def save(self, job: Job, expected_version: int) -> bool:
        """Optimistic write: False if someone else changed the job in between."""
        ...

    def query(
        self,
        workspace_id: WorkspaceId,
        publication_id: str | None = None,
        statuses: Sequence[JobStatus] | None = None,
        limit: int = 100,
    ) -> list[Job]: ...

    def changed_since(
        self, workspace_id: WorkspaceId, since: datetime, publication_id: str | None = None
    ) -> list[Job]: ...

    def claim_next(self, worker_id: str, now: datetime) -> Job | None: ...

    def report(
        self,
        job_id: str,
        now: datetime,
        progress: float,
        message: str,
        state: dict[str, Any],
    ) -> ControlFlags: ...

    def control_flags(self, job_id: str) -> ControlFlags: ...

    def finish(
        self,
        job_id: str,
        now: datetime,
        status: JobStatus,
        *,
        result: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None: ...

    def requeue_stale(self, older_than: datetime, now: datetime) -> int: ...

    def cancel_for_publication(
        self, workspace_id: WorkspaceId, publication_id: str, now: datetime
    ) -> int: ...
