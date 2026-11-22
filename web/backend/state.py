import sys
import os
import time
import shutil
import asyncio
import logging
from dataclasses import dataclass, field
from typing import Optional, Dict, List

from config import PROJECT_ROOT, METHODS_FOLDER, UPLOAD_ROOT

log = logging.getLogger(__name__)

# Add project root to sys.path so we can import method_protocol, method_loader, etc.
sys.path.insert(0, PROJECT_ROOT)
from method_loader import MethodLoader


@dataclass
class JobInfo:
    job_id: str
    status: str = "pending"  # pending, running, done, error
    queue: asyncio.Queue = field(default_factory=asyncio.Queue)
    results: Optional[Dict] = None
    error: Optional[str] = None
    output_folder: Optional[str] = None
    created_at: float = field(default_factory=time.time)


class AppState:
    def __init__(self):
        self.method_loader: Optional[MethodLoader] = None
        self.jobs: Dict[str, JobInfo] = {}

    def init_methods(self):
        self.method_loader = MethodLoader(METHODS_FOLDER)
        methods = self.method_loader.scan_methods()
        log.info("Loaded %d method(s)", len(methods))
        for err in self.method_loader.load_errors:
            log.warning("Method failed to load: %s", err)
        return methods

    def cleanup_old_jobs(self, max_age: int = 3600):
        """Drop finished jobs and delete the upload folder they worked on."""
        now = time.time()
        expired = [
            jid for jid, job in self.jobs.items()
            if job.status in ("done", "error") and now - job.created_at > max_age
        ]
        for jid in expired:
            self._delete_upload_folder(self.jobs.pop(jid).output_folder)
        if expired:
            log.info("Cleaned up %d old job(s)", len(expired))

    @staticmethod
    def _delete_upload_folder(folder: Optional[str]):
        """Remove a job's scratch folder — only ever inside UPLOAD_ROOT."""
        if not folder:
            return
        root = os.path.realpath(UPLOAD_ROOT)
        resolved = os.path.realpath(folder)
        if not resolved.startswith(root + os.sep):
            return
        try:
            shutil.rmtree(resolved, ignore_errors=True)
        except OSError:
            log.warning("Could not delete upload folder %s", resolved)


app_state = AppState()
