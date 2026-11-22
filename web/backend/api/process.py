"""API routes for processing jobs and SSE progress streaming."""

import os
import uuid
import asyncio
import threading
from typing import List, Optional, Dict

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from config import UPLOAD_ROOT
from state import app_state, JobInfo
from core.job_runner import run_job

router = APIRouter()


def _confined_upload_folder(path: str) -> str:
    """Resolve `path` and refuse anything outside UPLOAD_ROOT.

    Without this the request body picks the folder to read *and write* on the
    server, and the results ZIP hands it back to the caller.
    """
    root = os.path.realpath(UPLOAD_ROOT)
    resolved = os.path.realpath(path)
    if resolved != root and not resolved.startswith(root + os.sep):
        raise HTTPException(400, "path must be a folder returned by /api/upload")
    if not os.path.isdir(resolved):
        raise HTTPException(404, "Folder not found")
    return resolved


class SourceModel(BaseModel):
    type: str = "local"  # only "local" is supported (process in place)
    path: Optional[str] = None


class ProcessRequest(BaseModel):
    method_name: str
    processes: List[str]
    source: SourceModel
    params: Optional[Dict] = None


@router.post("/process")
async def start_processing(req: ProcessRequest):
    """Start a processing job. Returns job_id for SSE progress tracking."""
    # The uploaded folder is processed in place; outputs land next to the inputs.
    if not req.source.path:
        raise HTTPException(400, "path required")
    input_folder = _confined_upload_folder(req.source.path)

    # Find method
    method_instance = None
    for name, method_class in app_state.method_loader.loaded_methods.items():
        try:
            inst = method_class()
            if inst.get_name() == req.method_name:
                method_instance = inst
                break
        except Exception:
            continue

    if not method_instance:
        raise HTTPException(404, f"Method '{req.method_name}' not found")

    # Create job
    job_id = uuid.uuid4().hex
    loop = asyncio.get_running_loop()
    job = JobInfo(job_id=job_id, status="running", output_folder=input_folder)
    app_state.jobs[job_id] = job

    # Launch processing thread
    thread = threading.Thread(
        target=run_job,
        args=(method_instance, input_folder, req.processes, job, loop, req.params),
        daemon=True,
    )
    thread.start()

    return {"job_id": job_id}


@router.get("/progress/{job_id}")
async def stream_progress(job_id: str):
    """SSE endpoint for job progress events."""
    job = app_state.jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    async def event_stream():
        import json

        # Already finished (tab reloaded after the job ended): replay the
        # terminal event instead of blocking forever on an empty queue.
        if job.status in ("done", "error"):
            final = (
                {"type": "done", "results": job.results}
                if job.status == "done"
                else {"type": "error", "message": job.error}
            )
            yield f"data: {json.dumps(final)}\n\n"
            return

        while True:
            event = await job.queue.get()
            yield f"data: {json.dumps(event)}\n\n"
            if event["type"] in ("done", "error"):
                break

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
