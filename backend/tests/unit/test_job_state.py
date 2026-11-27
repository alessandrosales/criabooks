import pytest

from book_studio.generation.domain.job import Job, JobStatus
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import ConflictError
from book_studio.shared.ids import LOCAL_WORKSPACE_ID


def _job(status: JobStatus) -> Job:
    now = utcnow()
    return Job("j", LOCAL_WORKSPACE_ID, None, "t", {}, status, now, now)


def test_pause_queued_parks_immediately() -> None:
    job = _job(JobStatus.QUEUED).request_pause(utcnow())
    assert job.status is JobStatus.PAUSED
    assert job.version == 2


def test_pause_running_only_requests() -> None:
    job = _job(JobStatus.RUNNING).request_pause(utcnow())
    assert job.status is JobStatus.RUNNING
    assert job.pause_requested


def test_resume_withdraws_pending_pause() -> None:
    job = _job(JobStatus.RUNNING).request_pause(utcnow()).resume(utcnow())
    assert not job.pause_requested


def test_cancel_running_only_requests() -> None:
    job = _job(JobStatus.RUNNING).request_cancel(utcnow())
    assert job.cancel_requested and job.status is JobStatus.RUNNING


@pytest.mark.parametrize("status", [JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELLED])
def test_terminal_jobs_reject_transitions(status: JobStatus) -> None:
    job = _job(status)
    for change in (job.request_pause, job.resume, job.request_cancel):
        with pytest.raises(ConflictError):
            change(utcnow())
