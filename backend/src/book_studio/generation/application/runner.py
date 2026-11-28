"""Executes claimed jobs. Used by the worker process and by tests (``run_once``)."""

import logging
import threading
import traceback
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from pydantic import ValidationError as PydanticValidationError

from book_studio.generation.application.handlers import (
    CancelRequestedError,
    CancelToken,
    HandlerRegistry,
    PauseRequestedError,
    reset_cancel_token,
    set_cancel_token,
)
from book_studio.generation.domain.job import Job, JobStatus
from book_studio.generation.domain.ports import JobStore
from book_studio.shared.clock import utcnow
from book_studio.shared.ids import WorkspaceId

log = logging.getLogger("book_studio.worker")

STALE_AFTER = timedelta(seconds=60)
CANCEL_POLL_SECONDS = 0.25


class _Context:
    def __init__(
        self,
        store: JobStore,
        job: Job,
        clock: Callable[[], datetime],
        cancel_token: CancelToken,
    ) -> None:
        self._store = store
        self._job = job
        self._clock = clock
        self._cancel_token = cancel_token
        self._state: dict[str, Any] = dict(job.state)

    @property
    def state(self) -> dict[str, Any]:
        return self._state

    @property
    def job_id(self) -> str:
        return self._job.id

    @property
    def workspace_id(self) -> WorkspaceId:
        return self._job.workspace_id

    @property
    def publication_id(self) -> str | None:
        return self._job.publication_id

    def checkpoint(
        self,
        progress: float,
        message: str = "",
        state: dict[str, Any] | None = None,
        *,
        focus: str | None = None,
    ) -> None:
        if state is not None:
            self._state = dict(state)
        if focus:
            self._state["focus"] = focus
        else:
            self._state.pop("focus", None)
        flags = self._store.report(
            self._job.id, self._clock(), max(0.0, min(1.0, progress)), message, self._state
        )
        if flags.cancel_requested or self._cancel_token.is_cancelled:
            self._cancel_token.cancel()
            raise CancelRequestedError
        if flags.pause_requested:
            raise PauseRequestedError


class JobRunner:
    def __init__(
        self,
        store: JobStore,
        handlers: HandlerRegistry,
        worker_id: str,
        clock: Callable[[], datetime] = utcnow,
        cancel_poll_seconds: float = CANCEL_POLL_SECONDS,
    ) -> None:
        self._store = store
        self._handlers = handlers
        self._worker_id = worker_id
        self._clock = clock
        self._cancel_poll_seconds = cancel_poll_seconds

    def recover(self) -> int:
        """Re-queues jobs whose worker died (no heartbeat for ``STALE_AFTER``)."""
        now = self._clock()
        return self._store.requeue_stale(now - STALE_AFTER, now)

    def run_once(self) -> Job | None:
        job = self._store.claim_next(self._worker_id, self._clock())
        if job is None:
            return None
        self._execute(job)
        return self._store.get(job.workspace_id, job.id)

    def _start_cancel_watcher(
        self, job_id: str, token: CancelToken
    ) -> tuple[threading.Event, threading.Thread]:
        stop = threading.Event()

        def _watch() -> None:
            while not stop.wait(self._cancel_poll_seconds):
                try:
                    if self._store.control_flags(job_id).cancel_requested:
                        token.cancel()
                        return
                except Exception:  # pragma: no cover - transient DB read
                    return

        thread = threading.Thread(
            target=_watch, name=f"cancel-watch-{job_id[:8]}", daemon=True
        )
        thread.start()
        return stop, thread

    def _execute(self, job: Job) -> None:
        handler = self._handlers.get(job.type)
        if handler is None:
            self._finish(
                job,
                JobStatus.FAILED,
                error="O worker não reconheceu esta tarefa. Reinicie o worker e tente novamente.",
            )
            return
        token = CancelToken()
        ctx_token = set_cancel_token(token)
        stop_watch, watcher = self._start_cancel_watcher(job.id, token)
        try:
            payload = handler.payload_schema.model_validate(job.payload)
            result = handler(_Context(self._store, job, self._clock, token), payload)
        except PauseRequestedError:
            self._finish(job, JobStatus.PAUSED)
        except CancelRequestedError:
            self._finish(job, JobStatus.CANCELLED)
        except PydanticValidationError as exc:
            self._finish(
                job, JobStatus.FAILED, error=f"payload inválido: {exc.error_count()} erro(s)"
            )
        except Exception as exc:
            if token.is_cancelled:
                self._finish(job, JobStatus.CANCELLED)
            else:
                log.error("job %s failed\n%s", job.id, traceback.format_exc())
                self._finish(job, JobStatus.FAILED, error=str(exc) or type(exc).__name__)
        else:
            if token.is_cancelled or self._store.control_flags(job.id).cancel_requested:
                self._finish(job, JobStatus.CANCELLED)
            else:
                self._finish(job, JobStatus.SUCCEEDED, result=result or {})
        finally:
            stop_watch.set()
            watcher.join(timeout=1.0)
            reset_cancel_token(ctx_token)

    def _finish(
        self,
        job: Job,
        status: JobStatus,
        *,
        result: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:
        self._store.finish(job.id, self._clock(), status, result=result, error=error)
