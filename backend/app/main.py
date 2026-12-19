"""FastAPI entrypoint for RepoAtlas multi-page web studio and API."""

from __future__ import annotations

import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, Response

from app.core.analyzer import analyze_github_repo, analyze_local_repo
from app.core.cache import blueprint_cache
from app.core.developer_profile import get_developer_profile
from app.core.github_client import GitHubClientError, list_user_public_repos
from app.core.pdf_generator import render_pdf_bytes
from app.core.telemetry import telemetry
from app.models import AnalyzeRequest, BlueprintResponse, LocalAnalyzeRequest

UI_DIR = Path(__file__).parent / "web_ui"
_ARCH_CANDIDATES = [
    UI_DIR / "assets" / "showcase-arch.jpg",
    Path(r"C:\Users\reham\.gemini\antigravity\brain\2895dee5-f896-472a-a031-42d56f681dd6\repoatlas_architecture_1797357015759.jpg"),
]

app = FastAPI(
    title="RepoAtlas API",
    description="Automated Repository Documentation, Dependency Graph & Ethical Study Blueprint Engine",
    version="0.4.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _format_blueprint_response(blueprint: BlueprintResponse, output_format: str):
    if output_format == "markdown":
        return PlainTextResponse(
            content=blueprint.markdown_report,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{blueprint.repo.name}_blueprint.md"'},
        )
    if output_format == "html":
        return HTMLResponse(content=blueprint.html_report or "")
    if output_format == "pdf":
        telemetry.record_pdf_render()
        return Response(
            content=render_pdf_bytes(blueprint),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{blueprint.repo.name}_blueprint.pdf"'},
        )
    return blueprint


@app.middleware("http")
async def add_observability_headers(request: Request, call_next):
    t0 = time.perf_counter()
    telemetry.record_request()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
    return response


@app.get("/", include_in_schema=False)
async def serve_home():
    return FileResponse(UI_DIR / "home.html")


@app.get("/studio", include_in_schema=False)
async def serve_studio():
    return FileResponse(UI_DIR / "studio.html")


@app.get("/architecture", include_in_schema=False)
async def serve_architecture():
    return FileResponse(UI_DIR / "architecture.html")


@app.get("/about", include_in_schema=False)
async def serve_about():
    return FileResponse(UI_DIR / "about.html")


@app.get("/static/{filename}", include_in_schema=False)
async def serve_static(filename: str):
    allowed = {"nexa.css": "text/css", "nexa_shell.js": "application/javascript"}
    if filename not in allowed:
        raise HTTPException(status_code=404, detail="Static file not found")
    return FileResponse(UI_DIR / filename, media_type=allowed[filename])


@app.get("/assets/showcase-arch.jpg", include_in_schema=False)
async def serve_arch_img():
    for candidate in _ARCH_CANDIDATES:
        if candidate.exists():
            return FileResponse(candidate, media_type="image/jpeg")
    raise HTTPException(status_code=404, detail="Asset not found")


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "repoatlas-backend", "version": "0.5.0"}


@app.get("/health/ready")
async def readiness_check() -> dict[str, str]:
    return {
        "status": "ready",
        "cache_backend": blueprint_cache.backend_name,
        "version": "0.5.0",
    }


@app.get("/metrics", include_in_schema=False)
async def prometheus_metrics():
    return PlainTextResponse(
        content=telemetry.to_prometheus(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )


@app.get("/api/metrics")
async def json_metrics() -> dict:
    data = telemetry.to_dict()
    data["cache_backend"] = blueprint_cache.backend_name
    return data


@app.get("/api/developer")
async def developer_info():
    return get_developer_profile()


@app.get("/api/users/{username}/repos")
async def get_user_repositories(
    username: str,
    limit: int = Query(default=20, ge=1, le=50),
    language: str | None = Query(default=None),
) -> dict:
    try:
        repos = await list_user_public_repos(username=username, limit=limit, language=language)
    except GitHubClientError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return {"username": username, "count": len(repos), "repositories": repos}


@app.post("/api/analyze", response_model=BlueprintResponse)
async def analyze_repository(payload: AnalyzeRequest):
    try:
        blueprint = await analyze_github_repo(
            repo_url=payload.repo_url,
            include_code=payload.include_code,
            max_files=payload.max_files,
            developer=payload.developer,
            enable_ai=payload.enable_ai,
            ai_provider=payload.ai_provider,
            ai_api_key=payload.ai_api_key,
        )
    except GitHubClientError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return _format_blueprint_response(blueprint, payload.output_format)


@app.post("/api/analyze-local", response_model=BlueprintResponse)
async def analyze_local_repository(payload: LocalAnalyzeRequest):
    try:
        blueprint = analyze_local_repo(
            local_path=payload.local_path,
            include_code=payload.include_code,
            max_files=payload.max_files,
            developer=payload.developer,
            enable_ai=payload.enable_ai,
            ai_provider=payload.ai_provider,
            ai_api_key=payload.ai_api_key,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return _format_blueprint_response(blueprint, payload.output_format)
