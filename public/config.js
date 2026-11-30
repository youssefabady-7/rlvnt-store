// Same-origin everywhere (Vercel, Docker, uvicorn serving public/). Only file:// needs the local API.
window.RLVNT_API = location.protocol === "file:" ? "http://localhost:8000" : "";
