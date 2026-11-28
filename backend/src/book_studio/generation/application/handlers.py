"""Job handlers: what a job type does. Handlers are cooperative: they call ``checkpoint``."""

import contextlib
import threading
import time
from collections.abc import Callable
from contextvars import ContextVar, Token
from dataclasses import dataclass
from typing import Any, Protocol

from pydantic import BaseModel, Field

from book_studio.shared.ids import WorkspaceId


class PauseRequestedError(BaseException):
    """Raised at a checkpoint when the user asked to pause; the runner parks the job."""


class CancelRequestedError(BaseException):
    """Raised when the user asked to cancel the running job."""


class CancelToken:
    """Thread-safe cancellation signal shared between the runner watcher and active calls."""

    def __init__(self) -> None:
        self._event = threading.Event()
        self._lock = threading.Lock()
        self._callbacks: list[Callable[[], None]] = []

    @property
    def is_cancelled(self) -> bool:
        return self._event.is_set()

    def cancel(self) -> None:
        self._event.set()
        with self._lock:
            callbacks = list(self._callbacks)
            self._callbacks.clear()
        for fn in callbacks:
            with contextlib.suppress(Exception):
                fn()

    def on_cancel(self, callback: Callable[[], None]) -> Callable[[], None]:
        """Registers an abort callback (invoked immediately if already cancelled)."""
        run_now = False
        with self._lock:
            if self._event.is_set():
                run_now = True
            else:
                self._callbacks.append(callback)
        if run_now:
            with contextlib.suppress(Exception):
                callback()
            return lambda: None

        def _unregister() -> None:
            with self._lock:
                if callback in self._callbacks:
                    self._callbacks.remove(callback)

        return _unregister

    def check(self) -> None:
        if self._event.is_set():
            raise CancelRequestedError

    def wait(self, seconds: float) -> None:
        if self._event.wait(seconds):
            raise CancelRequestedError


_CURRENT_CANCEL_TOKEN: ContextVar[CancelToken | None] = ContextVar(
    "book_studio_cancel_token", default=None
)


def current_cancel_token() -> CancelToken | None:
    return _CURRENT_CANCEL_TOKEN.get()


def set_cancel_token(token: CancelToken | None) -> Token[CancelToken | None]:
    return _CURRENT_CANCEL_TOKEN.set(token)


def reset_cancel_token(reset_token: Token[CancelToken | None]) -> None:
    _CURRENT_CANCEL_TOKEN.reset(reset_token)


def check_cancelled() -> None:
    token = _CURRENT_CANCEL_TOKEN.get()
    if token is not None:
        token.check()


class JobContext(Protocol):
    @property
    def state(self) -> dict[str, Any]: ...

    @property
    def job_id(self) -> str: ...

    @property
    def workspace_id(self) -> WorkspaceId: ...

    @property
    def publication_id(self) -> str | None: ...

    def checkpoint(
        self,
        progress: float,
        message: str = "",
        state: dict[str, Any] | None = None,
        *,
        focus: str | None = None,
    ) -> None:
        """Persists progress/state and raises if a pause or cancel was requested.

        ``focus`` names what is being generated right now ("anchor", "bible", "cast",
        "outline", "cover", "character:<id>", "page:<id>", "chapter:<id>") so the UI can
        show a loading state on that item.
        """
        ...


class Handler(Protocol):
    @property
    def payload_schema(self) -> type[BaseModel]: ...

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None: ...


@dataclass(frozen=True, slots=True)
class HandlerInfo:
    type: str
    description: str
    payload_schema: dict[str, Any]


class HandlerRegistry:
    def __init__(self) -> None:
        self._handlers: dict[str, tuple[Handler, str]] = {}

    def register(self, job_type: str, handler: Handler, description: str = "") -> None:
        if job_type in self._handlers:
            raise ValueError(f"handler already registered: {job_type}")
        self._handlers[job_type] = (handler, description)

    def get(self, job_type: str) -> Handler | None:
        entry = self._handlers.get(job_type)
        return entry[0] if entry else None

    def info(self) -> list[HandlerInfo]:
        return [
            HandlerInfo(t, d, h.payload_schema.model_json_schema())
            for t, (h, d) in sorted(self._handlers.items())
        ]


class TickPayload(BaseModel):
    steps: int = Field(default=10, ge=1, le=100)
    delay_ms: int = Field(default=500, ge=0, le=5000)
    fail_at: int | None = Field(default=None, ge=1, le=100)


class TickHandler:
    """Diagnostics job: walks N steps. Exercises progress, pause/resume, cancel and SSE."""

    payload_schema = TickPayload

    def __init__(self, sleep: Callable[[float], None] = time.sleep) -> None:
        self._sleep = sleep

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, TickPayload)
        step = int(ctx.state.get("step", 0))
        while step < payload.steps:
            step += 1
            if payload.fail_at == step:
                raise RuntimeError(f"falha simulada no passo {step}")
            self._sleep(payload.delay_ms / 1000)
            ctx.checkpoint(step / payload.steps, f"Passo {step} de {payload.steps}", {"step": step})
        return {"steps": step}


def default_handlers() -> HandlerRegistry:
    registry = HandlerRegistry()
    registry.register("diagnostics.tick", TickHandler(), "Job de diagnóstico: N passos")
    return registry
