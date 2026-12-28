"""Windows instructor preview. Only the browser runs locally. Keep IAM tokens server-side."""
import argparse
import re
import shutil
import subprocess
from pathlib import Path

import httpx
import uvicorn
from fastapi import FastAPI, Request, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

ORIGIN = "http://127.0.0.1:8081"
READ = {"/", "/environment", "/web/app.js", "/web/style.css", "/web/card.svg"}
WRITE = {"/apps/bank_assistant/users/user/sessions", "/run"}


def preview(url: str, token: str) -> FastAPI:
    if not re.fullmatch(r"https://[a-z0-9.-]+\.run\.app", url) or not token:
        raise ValueError("Cloud Run adresi veya kimlik doğrulaması geçersiz.")
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])

    @app.api_route("/{path:path}", methods=["GET", "POST"])
    async def forward(request: Request):
        path = request.url.path
        if request.headers.get("host") != "127.0.0.1:8081":
            return Response(status_code=403)
        if request.method == "POST":
            if (path not in WRITE or request.headers.get("origin") != ORIGIN
                    or request.headers.get("content-type", "").split(";")[0] != "application/json"):
                return Response(status_code=403)
        elif path not in READ:
            return Response(status_code=404)
        try:
            async with httpx.AsyncClient(timeout=95, follow_redirects=False) as client:
                result = await client.request(
                    request.method, url + path, content=await request.body(),
                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                )
        except httpx.RequestError:
            return Response("Cloud Run bağlantısı kurulamadı.", status_code=502)
        headers = {"Cache-Control": "no-store"}
        for name in ("content-type", "content-security-policy"):
            if name in result.headers:
                headers[name] = result.headers[name]
        return Response(result.content, result.status_code, headers=headers)

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=str)
    project = parser.parse_args().project
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", project):
        parser.error("Geçersiz proje kimliği.")
    local = Path(__file__).resolve().parents[1] / ".venv-tools/google-cloud-sdk/bin/gcloud.cmd"
    cli = str(local) if local.is_file() else shutil.which("gcloud")
    if not cli:
        parser.error("Google Cloud CLI bulunamadı.")
    base = subprocess.check_output([
        cli, "run", "services", "describe", "adk-bank-demo", f"--project={project}",
        "--region=europe-west1", "--format=value(status.url)",
    ], text=True).strip()
    identity = subprocess.check_output([cli, "auth", "print-identity-token"], text=True).strip()
    print(f"{ORIGIN} -> {base}   |   Ctrl+C ile kapatin.")
    uvicorn.run(preview(base, identity), host="127.0.0.1", port=8081)
