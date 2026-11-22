"""API route for uploading data files from the user's PC.

The processing methods scan a folder in place, so we drop every uploaded file
(by basename) into a fresh temp folder and hand back that path. The frontend
then runs a method against it; outputs land in the same folder and are picked
up by the existing results ZIP download.
"""

import os
import tempfile
from typing import List

from fastapi import APIRouter, UploadFile, File, HTTPException

from config import UPLOAD_ROOT

router = APIRouter()


@router.post("/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    """Receive files, write them to a fresh temp folder, return its path."""
    if not files:
        raise HTTPException(400, "No files uploaded")

    temp_dir = tempfile.mkdtemp(prefix="d2c_", dir=UPLOAD_ROOT)
    names = []
    for f in files:
        name = os.path.basename(f.filename or "")
        if not name:
            continue
        dest = os.path.join(temp_dir, name)
        with open(dest, "wb") as out:
            while True:
                chunk = await f.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        names.append(name)

    if not names:
        raise HTTPException(400, "No valid files in upload")

    return {"path": temp_dir, "files": names}
