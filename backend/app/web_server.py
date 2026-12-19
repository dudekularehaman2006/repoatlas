"""Zero-uvicorn-needed Flask local server for RepoAtlas multi-page studio."""

from __future__ import annotations

import asyncio
import time
from pathlib import Path

from flask import Flask, Response, g, jsonify, request, send_file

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

app = Flask(__name__)


@app.before_request
def _start_timer():
    g._start_time = time.perf_counter()
    telemetry.record_request()


@app.after_request
def _add_latency_header(resp):
    start = getattr(g, "_start_time", None)
    if start is not None:
        resp.headers["X-Process-Time-Ms"] = f"{(time.perf_counter() - start) * 1000:.2f}"
    return resp


def _format_flask_response(blueprint: BlueprintResponse, output_format: str):
    if output_format == "markdown":
        return Response(
            blueprint.markdown_report,
            mimetype="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{blueprint.repo.name}_blueprint.md"'},
        )
    if output_format == "html":
        return Response(blueprint.html_report or "", mimetype="text/html; charset=utf-8")
    if output_format == "pdf":
        telemetry.record_pdf_render()
        return Response(
            render_pdf_bytes(blueprint),
            mimetype="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{blueprint.repo.name}_blueprint.pdf"'},
        )
    return jsonify(blueprint.model_dump())


@app.get("/")
def home():
    return send_file(UI_DIR / "home.html")


@app.get("/studio")
def studio():
    return send_file(UI_DIR / "studio.html")


@app.get("/architecture")
def architecture():
    return send_file(UI_DIR / "architecture.html")


@app.get("/about")
def about():
    return send_file(UI_DIR / "about.html")


@app.get("/static/<filename>")
def static_file(filename: str):
    allowed = {"nexa.css": "text/css", "nexa_shell.js": "application/javascript"}
    if filename not in allowed:
        return Response(status=404)
    return send_file(UI_DIR / filename, mimetype=allowed[filename])


@app.get("/assets/showcase-arch.jpg")
def showcase_arch():
    for candidate in _ARCH_CANDIDATES:
        if candidate.exists():
            return send_file(candidate, mimetype="image/jpeg")
    return Response(status=404)


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "repoatlas-local-server", "version": "0.5.0"})


@app.get("/health/ready")
def ready():
    return jsonify({"status": "ready", "cache_backend": blueprint_cache.backend_name, "version": "0.5.0"})


@app.get("/metrics")
def metrics():
    return Response(telemetry.to_prometheus(), mimetype="text/plain; version=0.0.4; charset=utf-8")


@app.get("/api/metrics")
def json_metrics():
    data = telemetry.to_dict()
    data["cache_backend"] = blueprint_cache.backend_name
    return jsonify(data)


@app.get("/api/developer")
def developer():
    return jsonify(get_developer_profile().model_dump())


@app.get("/api/users/<username>/repos")
def user_repos(username: str):
    limit = int(request.args.get("limit", 20))
    language = request.args.get("language")
    try:
        repos = asyncio.run(list_user_public_repos(username=username, limit=limit, language=language))
    except GitHubClientError as exc:
        return jsonify({"detail": str(exc)}), exc.status_code
    return jsonify({"username": username, "count": len(repos), "repositories": repos})


@app.post("/api/analyze")
def analyze_remote():
    try:
        payload = AnalyzeRequest(**(request.get_json(force=True) or {}))
        blueprint = asyncio.run(
            analyze_github_repo(
                repo_url=payload.repo_url,
                include_code=payload.include_code,
                max_files=payload.max_files,
                developer=payload.developer,
                enable_ai=payload.enable_ai,
                ai_provider=payload.ai_provider,
                ai_api_key=payload.ai_api_key,
            )
        )
    except GitHubClientError as exc:
        return jsonify({"detail": str(exc)}), exc.status_code
    except Exception as exc:
        return jsonify({"detail": str(exc)}), 400
    return _format_flask_response(blueprint, payload.output_format)


@app.post("/api/analyze-local")
def analyze_local():
    try:
        payload = LocalAnalyzeRequest(**(request.get_json(force=True) or {}))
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
        return jsonify({"detail": str(exc)}), 404
    except Exception as exc:
        return jsonify({"detail": str(exc)}), 400
    return _format_flask_response(blueprint, payload.output_format)


if __name__ == "__main__":
    print("Starting RepoAtlas Multi-Page Studio at http://127.0.0.1:8000")
    app.run(host="127.0.0.1", port=8000, debug=False)
