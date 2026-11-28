import asyncio
import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

from book_studio.bootstrap import Runtime
from book_studio.generation.api.router import _job_events
from book_studio.generation.application.handlers import HandlerRegistry, TickHandler
from book_studio.generation.application.runner import JobRunner
from book_studio.generation.application.service import JobService, JobStatus
from book_studio.shared.ids import LOCAL_WORKSPACE_ID as WS

FAST = {"steps": 3, "delay_ms": 0}


def _service(runtime: Runtime) -> JobService:
    return runtime.job_service()


def _runner(runtime: Runtime) -> JobRunner:
    return JobRunner(runtime.job_store, runtime.handlers, "test-worker")


def test_job_runs_to_success(runtime: Runtime) -> None:
    job = _service(runtime).enqueue(WS, "diagnostics.tick", FAST)
    done = _runner(runtime).run_once()
    assert done is not None and done.id == job.id
    assert done.status is JobStatus.SUCCEEDED
    assert done.progress == 1.0
    assert done.result == {"steps": 3}
    assert done.attempts == 1


def test_idle_queue_returns_none(runtime: Runtime) -> None:
    assert _runner(runtime).run_once() is None


def test_unknown_type_and_bad_payload_are_rejected(runtime: Runtime) -> None:
    from book_studio.shared.errors import InvalidInputError

    with pytest.raises(InvalidInputError):
        _service(runtime).enqueue(WS, "nope", {})
    with pytest.raises(InvalidInputError):
        _service(runtime).enqueue(WS, "diagnostics.tick", {"steps": 0})


def test_handler_failure_is_recorded(runtime: Runtime) -> None:
    _service(runtime).enqueue(WS, "diagnostics.tick", {"steps": 3, "delay_ms": 0, "fail_at": 2})
    done = _runner(runtime).run_once()
    assert done is not None
    assert done.status is JobStatus.FAILED
    assert done.error == "falha simulada no passo 2"


def _runtime_with_hook(runtime: Runtime, hook: Any) -> Runtime:
    """A tick handler whose sleep calls ``hook`` (to act mid-run, like a user would)."""
    handlers = HandlerRegistry()
    handlers.register("diagnostics.tick", TickHandler(sleep=lambda _s: hook()))
    return Runtime(
        runtime.settings,
        runtime.db,
        runtime.blobs,
        runtime.kinds,
        handlers,
        runtime.job_store,
        runtime.pdfx,
    )


def test_pause_mid_run_then_resume_continues_from_state(runtime: Runtime) -> None:
    svc = _service(runtime)
    job = svc.enqueue(WS, "diagnostics.tick", {"steps": 4, "delay_ms": 0})
    calls = {"n": 0}

    def pause_on_second_step() -> None:
        calls["n"] += 1
        if calls["n"] == 2:
            svc.pause(WS, job.id)

    rt = _runtime_with_hook(runtime, pause_on_second_step)
    runner = JobRunner(rt.job_store, rt.handlers, "w")
    paused = runner.run_once()
    assert paused is not None
    assert paused.status is JobStatus.PAUSED
    assert paused.state == {"step": 2}
    assert not paused.pause_requested

    assert runner.run_once() is None  # paused jobs are not claimed
    svc.resume(WS, job.id)
    done = runner.run_once()
    assert done is not None
    assert done.status is JobStatus.SUCCEEDED
    assert done.result == {"steps": 4}
    assert calls["n"] == 4  # resumed at step 3, did not redo steps 1-2
    assert done.attempts == 2


def test_cancel_mid_run(runtime: Runtime) -> None:
    svc = _service(runtime)
    job = svc.enqueue(WS, "diagnostics.tick", {"steps": 5, "delay_ms": 0})
    rt = _runtime_with_hook(runtime, lambda: svc.cancel(WS, job.id))
    done = JobRunner(rt.job_store, rt.handlers, "w").run_once()
    assert done is not None
    assert done.status is JobStatus.CANCELLED
    assert done.finished_at is not None


def test_cancel_aborts_blocking_call_immediately(runtime: Runtime) -> None:
    import threading
    import time

    from pydantic import BaseModel

    from book_studio.generation.application.handlers import current_cancel_token

    class _NoPayload(BaseModel):
        pass

    started = threading.Event()
    aborted = threading.Event()

    class _BlockingHandler:
        payload_schema = _NoPayload

        def __call__(self, ctx: Any, payload: BaseModel) -> dict[str, Any]:
            token = current_cancel_token()
            assert token is not None
            unregister = token.on_cancel(aborted.set)
            started.set()
            try:
                aborted.wait(timeout=10.0)
                token.check()
            finally:
                unregister()
            return {}

    handlers = HandlerRegistry()
    handlers.register("test.blocking", _BlockingHandler(), "blocking")
    svc = JobService(runtime.job_store, handlers)
    job = svc.enqueue(WS, "test.blocking", {})
    runner = JobRunner(runtime.job_store, handlers, "w", cancel_poll_seconds=0.05)

    result_box: list[Any] = []
    t0 = time.monotonic()
    worker = threading.Thread(target=lambda: result_box.append(runner.run_once()))
    worker.start()
    assert started.wait(timeout=2.0)
    svc.cancel(WS, job.id)
    worker.join(timeout=2.0)
    elapsed = time.monotonic() - t0

    assert not worker.is_alive()
    assert aborted.is_set()
    assert elapsed < 2.0
    assert result_box[0] is not None
    assert result_box[0].status is JobStatus.CANCELLED


def test_cancel_queued_and_invalid_transitions(runtime: Runtime) -> None:
    from book_studio.shared.errors import ConflictError

    svc = _service(runtime)
    job = svc.enqueue(WS, "diagnostics.tick", FAST)
    assert svc.cancel(WS, job.id).status is JobStatus.CANCELLED
    with pytest.raises(ConflictError):
        svc.resume(WS, job.id)
    with pytest.raises(ConflictError):
        svc.pause(WS, job.id)


def test_stale_running_job_is_requeued(runtime: Runtime) -> None:
    from datetime import timedelta

    from book_studio.shared.clock import utcnow

    svc = _service(runtime)
    job = svc.enqueue(WS, "diagnostics.tick", FAST)
    long_ago = utcnow() - timedelta(minutes=5)
    claimed = runtime.job_store.claim_next("dead-worker", long_ago)
    assert claimed is not None and claimed.status is JobStatus.RUNNING
    assert _runner(runtime).recover() == 1
    assert svc.get(WS, job.id).status is JobStatus.QUEUED


def test_jobs_api_flow(client: TestClient) -> None:
    types = client.get("/api/jobs/types").json()
    assert any(t["type"] == "diagnostics.tick" for t in types)
    job = client.post("/api/jobs", json={"type": "diagnostics.tick", "payload": FAST}).json()
    assert job["status"] == "queued"
    assert client.post(f"/api/jobs/{job['id']}/pause").json()["status"] == "paused"
    assert client.post(f"/api/jobs/{job['id']}/resume").json()["status"] == "queued"
    assert client.post(f"/api/jobs/{job['id']}/cancel").json()["status"] == "cancelled"
    assert client.post(f"/api/jobs/{job['id']}/cancel").status_code == 409
    listed = client.get("/api/jobs", params={"status": ["cancelled"]}).json()
    assert [j["id"] for j in listed] == [job["id"]]
    assert client.post("/api/jobs", json={"type": "nope"}).status_code == 422


def test_deleting_publication_cancels_its_jobs(
    client: TestClient, word_search: dict[str, Any]
) -> None:
    pub_id = word_search["id"]
    job = client.post(
        "/api/jobs",
        json={"type": "diagnostics.tick", "payload": FAST, "publication_id": pub_id},
    ).json()
    client.delete(f"/api/publications/{pub_id}")
    assert client.get(f"/api/jobs/{job['id']}").json()["status"] == "cancelled"


class _FakeRequest:
    def __init__(self, rounds: int) -> None:
        self._rounds = rounds

    async def is_disconnected(self) -> bool:
        self._rounds -= 1
        return self._rounds < 0


def test_sse_emits_each_job_version_once(runtime: Runtime) -> None:
    svc = _service(runtime)

    async def collect() -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        gen = _job_events(_FakeRequest(rounds=3), svc, WS, None, 0.0)  # type: ignore[arg-type]
        first = True
        async for event in gen:
            out.append(json.loads(event.data))
            if first:
                first = False
                svc.cancel(WS, out[0]["id"])
        return out

    job = svc.enqueue(WS, "diagnostics.tick", FAST)
    events = asyncio.run(collect())
    statuses = [(e["id"], e["status"]) for e in events]
    assert statuses == [(job.id, "queued"), (job.id, "cancelled")]
