"""Worker process (``book-studio-worker``): polls the DB-backed job queue (ADR-0011)."""

import logging
import os
import signal
import socket
import threading
from types import FrameType

from book_studio.bootstrap import build_runtime
from book_studio.generation.application.runner import JobRunner

log = logging.getLogger("book_studio.worker")

IDLE_POLL_SECONDS = 0.5


def serve(runner: JobRunner, stop: threading.Event) -> None:
    recovered = runner.recover()
    if recovered:
        log.info("re-queued %d interrupted job(s)", recovered)
    while not stop.is_set():
        job = runner.run_once()
        if job is None:
            stop.wait(IDLE_POLL_SECONDS)
        else:
            log.info("job %s (%s) → %s", job.id, job.type, job.status.value)


def run() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    runtime = build_runtime()
    worker_id = f"{socket.gethostname()}:{os.getpid()}"
    runner = JobRunner(runtime.job_store, runtime.handlers, worker_id)
    stop = threading.Event()

    def _stop(signum: int, _frame: FrameType | None) -> None:
        log.info("signal %d: finishing current job and stopping", signum)
        stop.set()

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)
    log.info("worker %s started", worker_id)
    serve(runner, stop)
