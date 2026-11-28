"""Job handlers: what a job type does. Handlers are cooperative: they call ``checkpoint``."""

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from pydantic import BaseModel, Field

from book_studio.shared.ids import WorkspaceId


class PauseRequestedError(Exception):
    """Raised at a checkpoint when the user asked to pause; the runner parks the job."""


class CancelRequestedError(Exception):
    """Raised at a checkpoint when the user asked to cancel."""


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
