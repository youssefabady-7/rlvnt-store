"""Docker entrypoint: the same FastAPI app as Vercel, plus the static site from public/ served at /.
Vercel keeps using index.py and its CDN; this file is only used by the Docker image."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))
from fastapi.staticfiles import StaticFiles  # noqa: E402
from app.main import app  # noqa: E402,F401

# Mounted last so /api/* and /health keep priority.
app.mount("/", StaticFiles(directory=str(ROOT / "public"), html=True), name="site")
