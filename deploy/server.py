"""Serve the banking UI and the standard ADK API from one origin."""
import os
from pathlib import Path

import uvicorn
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from google.adk.cli.fast_api import get_fast_api_app


BASE = Path(__file__).resolve().parent
WEB = BASE / "web"
HOST = "0.0.0.0" if os.getenv("K_SERVICE") else "127.0.0.1"
app = get_fast_api_app(
    agents_dir=str(BASE.parent / "src"),
    web=False,  # Dev UI stays local on the separate 'adk web' process.
    use_local_storage=False,
    session_service_uri="memory://",
    artifact_service_uri="memory://",
    bind_host=HOST,
)


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(WEB / "index.html", headers={
        "Cache-Control": "no-store",
        "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
    })


@app.get("/environment", include_in_schema=False)
async def environment():
    return {"revision": os.getenv("K_REVISION", "")}


app.mount("/web", StaticFiles(directory=WEB), name="bank-ui")

if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=int(os.getenv("PORT", "8090")))
