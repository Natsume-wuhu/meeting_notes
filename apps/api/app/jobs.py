from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Callable
from uuid import uuid4

from .models import JobRecord, JobStatus


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class JobTask:
    fn: Callable[..., dict[str, Any]]
    kwargs: dict[str, Any]


class JobManager:
    def __init__(self):
        from concurrent.futures import ThreadPoolExecutor

        self.executor = ThreadPoolExecutor(max_workers=4)
        self.lock = Lock()
        self.jobs: dict[str, JobRecord] = {}

    def create_job(self, meeting_id: str, job_type: str, task: JobTask) -> JobRecord:
        job_id = uuid4().hex
        rec = JobRecord(
            job_id=job_id,
            meeting_id=meeting_id,
            job_type=job_type,
            status=JobStatus.PENDING,
            created_at=utcnow(),
            updated_at=utcnow(),
            error=None,
            result=None,
        )
        with self.lock:
            self.jobs[job_id] = rec

        self.executor.submit(self._run, job_id, task)
        return rec

    def _run(self, job_id: str, task: JobTask) -> None:
        with self.lock:
            rec = self.jobs[job_id]
            rec.status = JobStatus.RUNNING
            rec.updated_at = utcnow()

        try:
            result = task.fn(**task.kwargs)
            with self.lock:
                rec = self.jobs[job_id]
                rec.status = JobStatus.SUCCEEDED
                rec.result = result
                rec.updated_at = utcnow()
        except Exception as e:
            with self.lock:
                rec = self.jobs[job_id]
                rec.status = JobStatus.FAILED
                rec.error = str(e)
                rec.updated_at = utcnow()

    def get_job(self, job_id: str) -> JobRecord | None:
        with self.lock:
            return self.jobs.get(job_id)