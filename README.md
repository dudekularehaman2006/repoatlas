# RepoAtlas

**Automated Repository Documentation, AST Dependency Graph, Ethical Open-Source Learning & DevOps Readiness Platform**

## Project Structure

```text
repoatlas/
├── .github/workflows/ci.yml   # GitHub Actions CI/CD (compile check, pytest, Docker build)
├── backend/                   # FastAPI / Flask server + AST Mapper + DevOps Auditor + ReportLab PDF
├── extension/                 # Chrome Extension (Manifest V3) for 1-click GitHub Blueprint export
├── docs/                      # Project technical blueprints
├── docker-compose.yml         # Multi-container stack (Redis 7 + RepoAtlas)
└── render.yaml                # Render Infrastructure-as-Code deployment spec
```

## DevOps & Observability Features

- **Multi-Stage Non-Root Docker + Healthcheck:** `backend/Dockerfile` + `backend/.dockerignore`
- **Multi-Container Stack:** `docker-compose.yml` running `redis:7-alpine` + `repoatlas`
- **CI/CD Pipeline:** `.github/workflows/ci.yml` (automated `compileall`, `pytest`, and Docker build gate)
- **Observability:** Prometheus `/metrics`, `/api/metrics`, `/health`, `/health/ready`, and `X-Process-Time-Ms` latency headers
- **DevOps Readiness Scorecard:** Audits any analyzed GitHub repo or local folder across 9 DevOps controls (CI/CD, Docker, Compose, IaC, automated tests, secret hygiene) and embeds the grade in `/studio`, HTML, and PDF exports

## Quick Start (Local Development)

```powershell
cd backend
pytest -v
python -m app.web_server
```

Open `http://127.0.0.1:8000`:
- `/` — Landing showcase
- `/studio` — GitHub URL, Username Explorer, Local Folder analyzer, DevOps Scorecard & Code Explorer
- `/architecture` — Live Observability (`/metrics`, `/health/ready`) & CI/CD pipeline overview
- `/about` — Architect profile & clickable social links (`developer_profile.json`)
