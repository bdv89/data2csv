import os
import tempfile

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
METHODS_FOLDER = os.path.join(PROJECT_ROOT, "Methods")

# Example only — the real path is internal network infrastructure and must be
# set via the SHARE_DESCRIPTIONS_PATH environment variable in deployment
# (NSSM: `nssm set DataToCSV AppEnvironmentExtra SHARE_DESCRIPTIONS_PATH=...`).
SHARE_DESCRIPTIONS_PATH = os.environ.get(
    "SHARE_DESCRIPTIONS_PATH",
    r"\\fileserver\share\method_descriptions",
)
# Where uploaded files land before processing. Each upload gets a fresh
# temp subfolder; the method scans that folder in place.
UPLOAD_ROOT = os.environ.get(
    "UPLOAD_ROOT",
    os.path.join(tempfile.gettempdir(), "data_to_csv_uploads"),
)
PADBRIDGE_BASE_URL = os.environ.get(
    "PADBRIDGE_BASE_URL",
    "http://mn-panda/padbridge/open-in-pad",
)

# Browsers that may call this API. "*" would let any page a lab user visits
# drive the API cross-origin, so it is not an option.
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.environ.get(
        "ALLOWED_ORIGINS",
        "http://mn-panda,http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if o.strip()
]

# No default: an unset token used to silently guard the admin routes with the
# hardcoded string "changeme". It must be configured explicitly.
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
if not ADMIN_TOKEN or ADMIN_TOKEN == "changeme":
    raise RuntimeError(
        "ADMIN_TOKEN must be set. "
        "For the NSSM service: nssm set DataToCSV AppEnvironmentExtra ADMIN_TOKEN=<secret>"
    )

os.makedirs(UPLOAD_ROOT, exist_ok=True)
