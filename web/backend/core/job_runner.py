"""Job runner: bridges sync method.process_folder() with async SSE via queue."""

import asyncio
import logging
from typing import Dict, List, Optional

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from method_protocol import ProcessCallbacks, ProcessResult

log = logging.getLogger(__name__)


def _result_to_dict(r: ProcessResult) -> dict:
    return {
        "input_file": os.path.basename(r.input_file),
        "success": r.success,
        "output_file": r.output_file,
        "error_message": r.error_message,
    }


def run_job(
    method_instance,
    input_folder: str,
    selected_processes: List[str],
    job,
    loop: asyncio.AbstractEventLoop,
    params: Optional[Dict] = None,
):
    """Run method.process_folder() in a thread.

    The job's terminal state is recorded here, not by whoever happens to be
    reading the SSE stream: a closed browser tab must not lose the results.
    """

    def push(event: dict):
        loop.call_soon_threadsafe(job.queue.put_nowait, event)

    callbacks = ProcessCallbacks()
    callbacks.on_file_start = lambda f: push({"type": "file_start", "filename": f})
    callbacks.on_file_complete = lambda r: push({
        "type": "file_complete",
        "success": r.success,
        "filename": os.path.basename(r.input_file),
        "message": r.error_message or r.output_file or "",
    })
    callbacks.on_progress = lambda c, t: push({"type": "progress", "current": c, "total": t})
    callbacks.on_log = lambda msg: push({"type": "log", "message": msg})

    try:
        results = method_instance.process_folder(
            input_folder=input_folder,
            selected_processes=selected_processes,
            callbacks=callbacks,
            params=params,
        )

        # Serialize results
        serialized = {}
        for process_name, result_list in results.items():
            serialized[process_name] = [_result_to_dict(r) for r in result_list]

        job.results = serialized
        job.status = "done"
        push({"type": "done", "results": serialized})

    except Exception as e:
        log.exception("Job %s failed (%s)", job.job_id, method_instance.get_name())
        job.error = str(e)
        job.status = "error"
        push({"type": "error", "message": str(e)})
