"""FastAPI backend for Data to CSV web application."""

import sys
import os
import asyncio
import logging
from contextlib import asynccontextmanager

# Add project root to sys.path for method_protocol, method_loader, Methods/
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import ALLOWED_ORIGINS
from state import app_state
from api.methods import router as methods_router
from api.process import router as process_router
from api.results import router as results_router
from api.upload import router as upload_router


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("data_to_csv")


@asynccontextmanager
async def lifespan(app: FastAPI):
    methods = app_state.init_methods()
    log.info("Ready - %d method(s) loaded", len(methods))

    async def cleanup_loop():
        while True:
            try:
                await asyncio.sleep(300)
                app_state.cleanup_old_jobs(max_age=3600)
            except asyncio.CancelledError:
                raise
            except Exception:
                # One bad sweep must not silently kill cleanup for the
                # lifetime of the process.
                log.exception("Job cleanup failed")

    task = asyncio.create_task(cleanup_loop())
    yield
    task.cancel()


app = FastAPI(title="Data to CSV API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(methods_router, prefix="/api", tags=["methods"])
app.include_router(process_router, prefix="/api", tags=["process"])
app.include_router(results_router, prefix="/api", tags=["results"])
app.include_router(upload_router, prefix="/api", tags=["upload"])


@app.get("/api/health")
def health_check():
    loader = app_state.method_loader
    return {
        "status": "ok",
        "methods_loaded": len(loader.loaded_methods) if loader else 0,
        # Methods that failed to import used to vanish from the UI with no
        # trace; surface them here instead.
        "load_errors": loader.load_errors if loader else [],
        "active_jobs": len(app_state.jobs),
    }


if __name__ == "__main__":
    import uvicorn
    dev = os.environ.get("DEV", "").lower() in ("1", "true")
    uvicorn.run("main:app", host="0.0.0.0", port=8098, reload=dev)
