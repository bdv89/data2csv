"""API routes for job results and file downloads."""

import os
import zipfile

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from state import app_state

router = APIRouter()


@router.get("/results/{job_id}")
def get_results(job_id: str):
    """Get final results for a completed job."""
    job = app_state.jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    return {
        "job_id": job_id,
        "status": job.status,
        "results": job.results,
        "error": job.error,
    }


@router.get("/results/{job_id}/download")
def download_results(job_id: str):
    """Download all output CSV files as a ZIP."""
    job = app_state.jobs.get(job_id)
    if not job or job.status != "done" or not job.results:
        raise HTTPException(404, "No results available")

    # Collect all output files
    output_files = []
    for process_name, results_list in job.results.items():
        for r in results_list:
            if r.get("success") and r.get("output_file"):
                path = r["output_file"]
                if os.path.isfile(path):
                    output_files.append(path)

    if not output_files:
        raise HTTPException(404, "No output files to download")

    # Stream the ZIP out as it is built — a folder of outputs can be large and
    # buffering it whole in RAM is a trivial way to take the service down.
    def zip_stream():
        buffer = _StreamBuffer()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for filepath in output_files:
                with open(filepath, "rb") as src, zf.open(os.path.basename(filepath), "w") as dst:
                    while chunk := src.read(1024 * 1024):
                        dst.write(chunk)
                        yield buffer.take()
                yield buffer.take()
        yield buffer.take()

    return StreamingResponse(
        zip_stream(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="results_{job_id}.zip"'},
    )


class _StreamBuffer:
    """Minimal write-only file object that hands its bytes over on demand."""

    def __init__(self):
        self._parts = []

    def write(self, data):
        self._parts.append(bytes(data))
        return len(data)

    def flush(self):
        pass

    def take(self) -> bytes:
        out = b"".join(self._parts)
        self._parts.clear()
        return out
