"""Unit tests for RepoAtlas Phase 1 core analyzers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.core.analyzer import analyze_local_repo
from app.core.ast_mapper import build_architecture_graph
from app.core.devops_auditor import audit_devops_readiness
from app.core.file_filter import build_folder_tree, is_ignored_path, redact_secrets
from app.core.github_client import GitHubClientError, parse_github_repo_url
from app.core.license_auditor import audit_license
from app.core.pdf_generator import render_pdf_bytes
from app.core.setup_extractor import extract_setup_guide
from app.core.software_links import build_download_links
from app.models import RepoSummary


def test_parse_github_repo_url_valid():
    assert parse_github_repo_url("https://github.com/fastapi/fastapi") == ("fastapi", "fastapi")
    assert parse_github_repo_url("github.com/pallets/flask.git") == ("pallets", "flask")


def test_parse_github_repo_url_rejects_non_github():
    with pytest.raises(GitHubClientError):
        parse_github_repo_url("http://127.0.0.1:8080/internal/repo")
    with pytest.raises(GitHubClientError):
        parse_github_repo_url("https://gitlab.com/user/repo")


def test_file_filter_and_secret_redaction():
    assert is_ignored_path("node_modules/react/index.js") is True
    assert is_ignored_path("assets/logo.png") is True
    assert is_ignored_path("src/main.py") is False

    sample = "OPENAI_API_KEY=sk-1234567890abcdefghij1234567890\nDEBUG=true"
    cleaned, count = redact_secrets(sample)
    assert "sk-1234567890" not in cleaned
    assert count >= 1


def test_license_auditor_mit_and_unlicensed():
    mit = audit_license("MIT", None, "octocat/hello", "abcdef123456")
    assert mit.category == "permissive"
    assert mit.spdx_id == "MIT"

    unlicensed = audit_license(None, None, "student/private-notes", "1234567")
    assert unlicensed.category == "unlicensed"
    assert unlicensed.spdx_id == "NONE"


def test_setup_extractor_parses_manifests():
    files = {
        "package.json": '{"dependencies": {"next": "15.0.0", "react": "19.0.0"}, "scripts": {"dev": "next dev"}}',
        "requirements.txt": "fastapi==0.115.0\nuvicorn==0.30.0\n",
        ".env.example": "DATABASE_URL=postgres://...\nGITHUB_TOKEN=\n",
    }
    guide = extract_setup_guide(files, "TypeScript")
    assert "Next.js" in guide.detected_stack
    assert "FastAPI" in guide.detected_stack
    assert "DATABASE_URL" in guide.env_variables
    assert "GITHUB_TOKEN" in guide.env_variables
    assert any("npm run dev" in cmd for cmd in guide.run_commands)


def test_build_folder_tree():
    tree = build_folder_tree(["README.md", "src/app.py", "src/utils/helpers.py"])
    assert "src/" in tree
    assert "app.py" in tree


def test_analyze_local_repo_and_render_pdf(tmp_path: Path):
    (tmp_path / "LICENSE").write_text("MIT License\nPermission is hereby granted, free of charge...", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("fastapi==0.115.0\n", encoding="utf-8")
    (tmp_path / ".env.example").write_text("API_KEY=your_key_here\n", encoding="utf-8")
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    (src_dir / "main.py").write_text(
        'SECRET = "sk-1234567890abcdefghijklmnop"\nprint("hello")\n',
        encoding="utf-8",
    )

    blueprint = analyze_local_repo(str(tmp_path))
    assert blueprint.license_audit.spdx_id == "MIT"
    assert "FastAPI" in blueprint.setup_guide.detected_stack
    assert blueprint.redacted_secrets_total >= 1

    pdf_bytes = render_pdf_bytes(blueprint)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1000
    assert blueprint.html_report is not None
    assert "Code Explorer" in blueprint.html_report
    assert "Lovely Professional University" in blueprint.html_report
    assert "Semester" not in blueprint.html_report
    assert "Rehaman" in blueprint.html_report


def test_ast_mapper_and_clickable_links():
    files = {
        "app/main.py": "from app.core import helper\n@app.get('/health')\ndef health():\n    return {'ok': True}\n",
        "app/core.py": "def helper():\n    return 1\n",
    }
    graph = build_architecture_graph(files)
    assert "app/main.py" in graph.entrypoints
    assert any("GET /health" in r for r in graph.detected_routes)
    assert any(e.source == "app/main.py" and e.target == "app/core.py" for e in graph.edges)

    repo = RepoSummary(
        owner="octocat",
        name="demo",
        full_name="octocat/demo",
        html_url="https://github.com/octocat/demo",
        default_branch="main",
        commit_sha="abcdef1234567",
        primary_language="Python",
    )
    guide = extract_setup_guide({"requirements.txt": "fastapi==0.115.0\n"}, "Python")
    links = build_download_links(repo, guide, ["app/main.py"])
    urls = [l.url for l in links]
    assert "https://github.com/octocat/demo/archive/refs/heads/main.zip" in urls
    assert "https://www.python.org/downloads/" in urls
    assert "https://pypi.org/project/fastapi/" in urls
    assert "https://raw.githubusercontent.com/octocat/demo/abcdef1234567/app/main.py" in urls


def test_multipage_web_routes_and_extension_manifest(tmp_path: Path):
    from app.web_server import app as flask_app

    client = flask_app.test_client()
    for route in ("/", "/studio", "/architecture", "/about", "/static/nexa.css", "/static/nexa_shell.js", "/api/developer"):
        resp = client.get(route)
        assert resp.status_code == 200, f"Route failed: {route}"

    (tmp_path / "app.py").write_text("print('ok')\n", encoding="utf-8")
    pdf_resp = client.post(
        "/api/analyze-local",
        json={"local_path": str(tmp_path), "output_format": "pdf"},
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.mimetype == "application/pdf"
    assert pdf_resp.data.startswith(b"%PDF-")

    manifest_path = Path(__file__).resolve().parents[2] / "extension" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["manifest_version"] == 3


def test_devops_auditor_and_observability_endpoints():
    from app.web_server import app as flask_app

    audit = audit_devops_readiness(
        [
            ".github/workflows/ci.yml",
            "backend/Dockerfile",
            "backend/.dockerignore",
            "docker-compose.yml",
            "render.yaml",
            "backend/tests/test_core.py",
            ".gitignore",
            ".env.example",
        ],
        redacted_secrets_total=0,
    )
    assert audit.score >= 90
    assert audit.grade == "A"
    assert "Docker" in audit.detected_tools
    assert "GitHub Actions" in audit.detected_tools

    client = flask_app.test_client()
    ready = client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.get_json()["status"] == "ready"
    assert "X-Process-Time-Ms" in ready.headers

    prom = client.get("/metrics")
    assert prom.status_code == 200
    assert "repoatlas_requests_total" in prom.data.decode("utf-8")


def test_ai_insights_deterministic_fallback_and_pdf_render(tmp_path: Path):
    (tmp_path / "app.py").write_text("def run():\n    return 'ok'\n", encoding="utf-8")
    bp = analyze_local_repo(str(tmp_path), enable_ai=True)
    assert bp.ai_insights is not None
    assert bp.ai_insights.enabled is True
    assert bp.ai_insights.provider_used == "deterministic-ast"
    assert len(bp.ai_insights.viva_questions) == 5
    assert "Viva Prep" in bp.markdown_report
    assert "Viva Prep" in (bp.html_report or "")

    pdf_bytes = render_pdf_bytes(bp)
    assert pdf_bytes.startswith(b"%PDF-")


def test_github_401_token_fallback(monkeypatch):
    import asyncio
    import httpx
    from app.core import github_client

    monkeypatch.setenv("GITHUB_TOKEN", "bad_expired_token_123456")

    class DummyClient:
        async def get(self, url, params=None, headers=None):
            req = httpx.Request("GET", url, headers=headers)
            if headers and "Authorization" in headers:
                return httpx.Response(401, request=req)
            return httpx.Response(200, request=req, json={"ok": True})

    resp = asyncio.run(github_client._github_get(DummyClient(), "https://api.github.com/test"))
    assert resp.status_code == 200


def test_fastapi_app_health_and_metrics():
    from fastapi.testclient import TestClient
    from app.main import app as fastapi_app

    client = TestClient(fastapi_app)
    r = client.get("/health/ready")
    assert r.status_code == 200
    assert r.json()["status"] == "ready"
    m = client.get("/metrics")
    assert m.status_code == 200
    assert "repoatlas_requests_total" in m.text







