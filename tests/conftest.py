"""Put the project on sys.path so tests can import Methods/ and the backend."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

for path in (ROOT, os.path.join(ROOT, "Methods"), os.path.join(ROOT, "web", "backend")):
    if path not in sys.path:
        sys.path.insert(0, path)

# The backend refuses to start on a default token; tests only need it set.
os.environ.setdefault("ADMIN_TOKEN", "test-token")
