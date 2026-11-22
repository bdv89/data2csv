"""API routes for method listing, descriptions, and downloads."""

import os
import io
import json
import re
import secrets
import zipfile
from datetime import datetime, timezone
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from state import app_state
from config import METHODS_FOLDER, SHARE_DESCRIPTIONS_PATH, PADBRIDGE_BASE_URL, ADMIN_TOKEN

router = APIRouter()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _read_meta(folder: str) -> dict | None:
    """Read meta.json from a method folder, or None if missing."""
    meta_path = os.path.join(folder, "meta.json")
    if not os.path.isfile(meta_path):
        return None
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _write_meta(folder: str, meta: dict):
    """Write meta.json to a method folder."""
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)


def _slugify(name: str) -> str:
    """Turn a display name into a filesystem-safe slug."""
    slug = name.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s-]+", "_", slug)
    return slug


def _build_etherpad_url(slug: str) -> str:
    """Build a padbridge URL for a method description file on the share."""
    file_path = os.path.join(SHARE_DESCRIPTIONS_PATH, f"{slug}.txt")
    return f"{PADBRIDGE_BASE_URL}?file={quote(file_path)}"


def _resolve_slug(method_name: str) -> str:
    """Map a method display name to its folder slug (loaded or requested)."""
    _, desc_folder, _ = _find_method_file(method_name)
    if desc_folder:
        return os.path.basename(desc_folder)
    if os.path.isdir(METHODS_FOLDER):
        for entry in os.listdir(METHODS_FOLDER):
            meta = _read_meta(os.path.join(METHODS_FOLDER, entry))
            if meta and meta.get("name") == method_name:
                return entry
    raise HTTPException(404, "Method not found")


def _find_method_file(method_name: str):
    """Find the .py file and description folder for a method by display name."""
    if not app_state.method_loader:
        raise HTTPException(500, "Methods not loaded")

    for name, method_class in app_state.method_loader.loaded_methods.items():
        try:
            instance = method_class()
            if instance.get_name() == method_name:
                module = type(instance).__module__
                py_file = os.path.join(METHODS_FOLDER, f"{module}.py")
                desc_folder = os.path.join(METHODS_FOLDER, module)
                return py_file, desc_folder, instance
        except Exception:
            continue
    return None, None, None


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/methods")
def list_methods():
    """List all available methods with their processes and status."""
    if not app_state.method_loader:
        raise HTTPException(500, "Methods not loaded")

    methods = []
    seen_folders = set()

    # 1) Loaded methods (have a working .py)
    for name, method_class in app_state.method_loader.loaded_methods.items():
        try:
            instance = method_class()
            processes = [
                {
                    "name": p.name,
                    "description": p.description,
                    "file_extensions": p.file_extensions,
                }
                for p in instance.get_processes()
            ]
            has_params = instance.get_parameters_schema() is not None

            module = type(instance).__module__
            desc_folder = os.path.join(METHODS_FOLDER, module)
            desc_file = os.path.join(desc_folder, "description.md")
            has_description = os.path.isfile(desc_file)

            meta = _read_meta(desc_folder)
            status = meta.get("status", "validated") if meta else "validated"
            etherpad_url = meta.get("etherpad_url") if meta else None

            methods.append({
                "name": instance.get_name(),
                "processes": processes,
                "has_parameters": has_params,
                "has_description": has_description,
                "status": status,
                "etherpad_url": etherpad_url,
            })
            seen_folders.add(module)
        except Exception as e:
            print(f"Error loading method {name}: {e}")

    # 2) Requested methods (folders with meta.json but no .py)
    if os.path.isdir(METHODS_FOLDER):
        for entry in os.listdir(METHODS_FOLDER):
            folder = os.path.join(METHODS_FOLDER, entry)
            if not os.path.isdir(folder) or entry in seen_folders or entry.startswith(("_", ".")):
                continue
            if entry == "pending":
                continue
            meta = _read_meta(folder)
            if not meta:
                continue

            methods.append({
                "name": meta.get("name", entry),
                "processes": [],
                "has_parameters": False,
                "has_description": False,
                "status": meta.get("status", "requested"),
                "etherpad_url": meta.get("etherpad_url"),
                "requested_by": meta.get("requested_by"),
            })

    return {"methods": methods}


@router.post("/methods/reload")
def reload_methods(x_admin_token: str = Header(None)):
    """Rescan Methods/ without restarting the service (admin only).

    The loader re-executes each module, so this picks up new *and* edited
    scripts. It does not reload modules a method imports (spectro_common.py,
    method_protocol.py): those stay cached and still need a real restart.
    """
    if not secrets.compare_digest(x_admin_token or "", ADMIN_TOKEN):
        raise HTTPException(403, "Invalid admin token")

    loaded = app_state.init_methods()
    return {
        "loaded": sorted(loaded),
        "errors": app_state.method_loader.load_errors,
    }


@router.get("/methods/{method_name}/schema")
def get_method_schema(method_name: str):
    """Get parameter schema for a method (or null if no params needed)."""
    if not app_state.method_loader:
        raise HTTPException(500, "Methods not loaded")

    for name, method_class in app_state.method_loader.loaded_methods.items():
        try:
            instance = method_class()
            if instance.get_name() == method_name:
                return {"schema": instance.get_parameters_schema()}
        except Exception:
            continue

    raise HTTPException(404, f"Method '{method_name}' not found")


@router.get("/methods/{method_name}/description")
def get_method_description(method_name: str):
    """Get the method text shown in the panel.

    description.md is the single source of truth for a delivered method: it is
    what ships in the ZIP and what git versions alongside the code. The
    Etherpad pad is for *requested* methods only — once someone writes the
    script, the pad's text is copied into description.md and the pad drops out.
    """
    py_file, desc_folder, instance = _find_method_file(method_name)
    if not instance:
        raise HTTPException(404, f"Method '{method_name}' not found")

    desc_file = os.path.join(desc_folder, "description.md")
    if not os.path.isfile(desc_file):
        raise HTTPException(404, "No description available")

    with open(desc_file, "r", encoding="utf-8") as f:
        content = f.read()

    return {"description": content}


@router.get("/methods/{method_name}/pad")
def get_method_pad(method_name: str):
    """Ensure the comments pad exists on the share, return its padbridge URL.

    padbridge opens an existing file (errors if missing), so we create it first.
    """
    slug = _resolve_slug(method_name)
    file_path = os.path.join(SHARE_DESCRIPTIONS_PATH, f"{slug}_comments.txt")

    if not os.path.exists(file_path):
        os.makedirs(SHARE_DESCRIPTIONS_PATH, exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("")

    return {"url": f"{PADBRIDGE_BASE_URL}?file={quote(file_path)}"}


@router.get("/methods/{method_name}/download")
def download_method(method_name: str):
    """Download ZIP containing the method .py file and its description."""
    py_file, desc_folder, instance = _find_method_file(method_name)
    if not instance:
        raise HTTPException(404, f"Method '{method_name}' not found")

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        if os.path.isfile(py_file):
            zf.write(py_file, os.path.basename(py_file))
        desc_file = os.path.join(desc_folder, "description.md")
        if os.path.isfile(desc_file):
            zf.write(desc_file, "description.md")

    zip_buffer.seek(0)
    safe_name = method_name.replace(" ", "_").lower()

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={safe_name}.zip"},
    )


# ---------------------------------------------------------------------------
# Method request (any user)
# ---------------------------------------------------------------------------

class MethodRequest(BaseModel):
    name: str
    requested_by: str = ""


@router.post("/methods/request")
def request_method(body: MethodRequest):
    """Create a new method request — creates folder + meta.json + etherpad link."""
    slug = _slugify(body.name)
    if not slug:
        raise HTTPException(400, "Invalid method name")

    folder = os.path.join(METHODS_FOLDER, slug)
    if os.path.exists(folder):
        # Folder exists — check if it's already a loaded method
        meta = _read_meta(folder)
        if meta:
            return {
                "name": body.name,
                "slug": slug,
                "status": meta.get("status"),
                "etherpad_url": meta.get("etherpad_url"),
                "message": "Method request already exists",
            }
        raise HTTPException(409, f"A method folder '{slug}' already exists")

    etherpad_url = _build_etherpad_url(slug)

    meta = {
        "name": body.name,
        "status": "requested",
        "etherpad_url": etherpad_url,
        "requested_by": body.requested_by,
        "requested_at": datetime.now(timezone.utc).isoformat(),
    }
    _write_meta(folder, meta)

    return {
        "name": body.name,
        "slug": slug,
        "status": "requested",
        "etherpad_url": etherpad_url,
    }


# ---------------------------------------------------------------------------
# Admin: update method status
# ---------------------------------------------------------------------------

class StatusUpdate(BaseModel):
    status: str  # requested, in_progress, validated, rejected


@router.patch("/methods/{method_name}/status")
def update_method_status(
    method_name: str,
    body: StatusUpdate,
    x_admin_token: str = Header(None),
):
    """Update the status of a method (admin only)."""
    if not secrets.compare_digest(x_admin_token or "", ADMIN_TOKEN):
        raise HTTPException(403, "Invalid admin token")

    allowed = {"requested", "in_progress", "validated", "rejected", "hidden"}
    if body.status not in allowed:
        raise HTTPException(400, f"Status must be one of: {', '.join(sorted(allowed))}")

    # Try to find the method folder — either a loaded method or a request-only folder
    folder = None

    # Check loaded methods
    if app_state.method_loader:
        for name, method_class in app_state.method_loader.loaded_methods.items():
            try:
                instance = method_class()
                if instance.get_name() == method_name:
                    module = type(instance).__module__
                    folder = os.path.join(METHODS_FOLDER, module)
                    break
            except Exception:
                continue

    # Check request-only folders
    if not folder and os.path.isdir(METHODS_FOLDER):
        for entry in os.listdir(METHODS_FOLDER):
            entry_folder = os.path.join(METHODS_FOLDER, entry)
            if not os.path.isdir(entry_folder):
                continue
            meta = _read_meta(entry_folder)
            if meta and meta.get("name") == method_name:
                folder = entry_folder
                break

    if not folder:
        raise HTTPException(404, f"Method '{method_name}' not found")

    meta = _read_meta(folder) or {}
    meta["status"] = body.status
    _write_meta(folder, meta)

    return meta
