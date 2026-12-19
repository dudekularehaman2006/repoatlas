<div align="center">

# RepoAtlas

**Automated Repository Documentation, AST Dependency Graph, Ethical Open-Source Learning & DevOps Readiness Platform**

[![RepoAtlas CI](https://github.com/dudekularehaman2006/repoatlas/actions/workflows/ci.yml/badge.svg)](https://github.com/dudekularehaman2006/repoatlas/actions/workflows/ci.yml)
[![Live App](https://img.shields.io/badge/Live%20Demo-Render-00d9ff?style=flat-square)](https://repoatlas-9mn6.onrender.com)
[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-Multi--Stage-2496ED?style=flat-square&logo=docker&logoColor=white)](backend/Dockerfile)
[![Chrome Extension](https://img.shields.io/badge/Chrome%20Extension-Manifest%20V3-4285F4?style=flat-square&logo=googlechrome&logoColor=white)](extension/README.md)

[Live Studio](https://repoatlas-9mn6.onrender.com/studio) · [Architecture & Metrics](https://repoatlas-9mn6.onrender.com/architecture) · [About Architect](https://repoatlas-9mn6.onrender.com/about) · [Chrome Extension](extension/README.md)

</div>

---

## About RepoAtlas

**RepoAtlas** is a developer comprehension, static code analysis, and DevOps auditing platform built to eliminate the friction of understanding unfamiliar GitHub repositories.

Students, freshers, and engineers regularly browse public repositories to learn how real systems are structured—yet doing so manually requires cloning heavy dependency trees, hunting for undocumented `.env` variables, clicking through nested folders, and risking accidental license violations.

Given any **public GitHub repository URL**, **GitHub username**, or **local project folder**, RepoAtlas deterministically inspects the codebase and compiles a structured, attribution-safe **Study Blueprint** exportable as:

- **University / Enterprise Bookmarked PDF** (clickable Table of Contents, sidebar bookmarks, vector AST box diagram, clickable runtime/package/source links, and boxed file cards)
- **Sectioned Standalone HTML Dossier** (multi-section navigation + 2-pane interactive Code Explorer)
- **AI-Ready Markdown Blueprint** (complete with Mermaid dependency graph & TOC)

> **Why RepoAtlas Is Not a Simple LLM Wrapper:** Core architecture mapping (`ast` / import parsing), manifest extraction, secret redaction, SPDX license auditing, and the 9-control DevOps Readiness Scorecard all run **100% deterministically without an LLM**. An optional grounded AI layer (`Gemini` / `Groq`) can be toggled on to summarize extracted metadata and generate tailored viva/interview questions.

---

## System Architecture

<div align="center">
  <img src="backend/app/web_ui/assets/showcase-arch.jpg" alt="RepoAtlas System Architecture" width="100%" />
</div>

```mermaid
flowchart LR
    A["Input: GitHub URL / Username / Local Dir / Chrome MV3"] --> B["Resolve HEAD Commit SHA"]
    B --> C{"Commit-SHA Cache Hit?"}
    C -- "Yes" --> H["Return Cached Blueprint"]
    C -- "No" --> D["Noise Filter + Regex Secret Redactor"]
    D --> E1["SPDX License & Ethics Auditor"]
    D --> E2["Manifest & Setup Extractor"]
    D --> E3["AST & Import Dependency Mapper"]
    D --> E4["9-Control DevOps Readiness Auditor"]
    E1 & E2 & E3 & E4 --> F["Optional Grounded AI Viva Explainer"]
    F --> G["ReportLab Bookmarked PDF / Sectioned HTML / Markdown"]
    G --> H
```

---

## Core Capabilities

| Module | Implementation | What It Delivers |
| :--- | :--- | :--- |
| **Dual GitHub Discovery** | `github_client.py` | Accepts public `github.com` URLs (SSRF-validated) or browses any GitHub username's public repositories; auto-falls back to unauthenticated requests if a `GITHUB_TOKEN` returns `401`. |
| **Noise Filter & Secret Redactor** | `file_filter.py` | Ignores `node_modules`, `.git`, lockfiles, and binaries; prioritizes entrypoints and configs; masks leaked API keys/tokens (`sk-`, `AKIA`, `ghp_`, `AIza`, private keys) before export. |
| **SPDX License & Ethics Guard** | `license_auditor.py` | Classifies `MIT`, `Apache-2.0`, `BSD`, `GPL`, or `NONE` (All Rights Reserved) and embeds mandatory permissions, attribution, and academic non-plagiarism notices. |
| **Setup & Software Links** | `setup_extractor.py`, `software_links.py` | Parses `package.json`, `requirements.txt`, `pyproject.toml`, `pom.xml`, `Dockerfile`, and `.env.example` into run commands + clickable installer/PyPI/npm/ZIP/raw-file URLs. |
| **AST Dependency Graph** | `ast_mapper.py` | Extracts Python AST imports, JS/TS imports, entrypoints, and HTTP routes into a Mermaid flowchart and a native vector diagram inside PDFs. |
| **DevOps Readiness Scorecard** | `devops_auditor.py` | Audits 9 engineering controls (CI/CD, Dockerfile, Compose, `.dockerignore`, IaC, tests, automation, git/env hygiene, secret safety) for a `0–100` maturity score and Grade (`A–D`). |
| **Bookmarked PDF & HTML Compilers** | `pdf_generator.py`, `blueprint_builder.py` | Generates PDFs with clickable internal TOC links + sidebar bookmarks, and sectioned HTML with a 2-pane Code Explorer (zero endless vertical scrolling). |
| **Optional AI & Viva Prep** | `ai_explainer.py` | Uses `google-genai` or `groq` (with deterministic offline fallback) over compressed AST metadata to generate an architectural brief and 5 tailored interview questions. |
| **Chrome Extension (MV3)** | `extension/` | Injects a 1-click **RepoAtlas Blueprint** button directly onto public GitHub repository pages and opens `/studio?repo=...`. |

---

## Multi-Page Web App & API Endpoints

### Web Pages
| Route | Page | Purpose |
| :--- | :--- | :--- |
| `/` | **Home** | Overview, Liquid 3D centerpiece, feature matrix, workflow steps, and export deliverables. |
| `/studio` | **Repository Studio** | Analyze GitHub URLs, browse usernames, or test offline local folders with 8 sectioned tabs + 1-click PDF/HTML/Markdown exports. |
| `/architecture` | **Architecture & Observability** | Live `/health/ready` and Prometheus `/metrics` telemetry + CI/CD & Docker architecture breakdown. |
| `/about` | **About Architect** | Developer profile, core technical stack, clickable social links, and inline profile customizer. |

### REST & Observability API
| Method & Endpoint | Description |
| :--- | :--- |
| `GET /api/users/{username}/repos` | List public repositories for a GitHub user (`?limit=`, `?language=`). |
| `POST /api/analyze` | Analyze a public GitHub URL (`output_format`: `json`, `pdf`, `html`, or `markdown`). |
| `POST /api/analyze-local` | Analyze a local directory offline (`json`, `pdf`, `html`, or `markdown`). |
| `GET /api/developer` | Fetch the configured architect profile from `developer_profile.json`. |
| `GET /health` & `GET /health/ready` | Liveness and readiness probes (reports active cache backend: `redis` or `in-memory-ttl`). |
| `GET /metrics` & `GET /api/metrics` | Prometheus OpenMetrics (`repoatlas_requests_total`, `repoatlas_analyses_total`, `repoatlas_cache_hits_total`, `repoatlas_pdf_renders_total`, `repoatlas_secrets_redacted_total`) and JSON telemetry. |

---

## DevOps, CI/CD & Container Architecture

- **Multi-Stage Non-Root Docker (`backend/Dockerfile`):** Builds dependency wheels in a `builder` stage and copies into a minimal `python:3.12-slim` `runtime` image running as non-root user `repoatlas`, complete with a native `HEALTHCHECK` against `/health` and `.dockerignore` hygiene.
- **Docker Compose Stack (`docker-compose.yml`):** Orchestrates `redis:7-alpine` (with `redis-cli ping` healthcheck) alongside `repoatlas` for commit-SHA caching.
- **GitHub Actions CI/CD (`.github/workflows/ci.yml`):** Automatically runs `python -m compileall`, `pytest -v`, and `docker build` verification on pushes and pull requests to `main`/`master`.
- **Render Blueprint IaC (`render.yaml`):** Declarative cloud deployment configuration powering the live instance at `https://repoatlas-9mn6.onrender.com`.

---

## Project Structure

```text
repoatlas/
├── .github/workflows/ci.yml        # GitHub Actions CI/CD pipeline
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── ai_explainer.py     # Optional Gemini/Groq + deterministic viva generator
│   │   │   ├── analyzer.py         # GitHub & local analysis orchestrator + caching
│   │   │   ├── ast_mapper.py       # Python AST & JS/TS import/route graph builder
│   │   │   ├── blueprint_builder.py# Markdown & sectioned HTML Code Explorer compiler
│   │   │   ├── cache.py            # Redis + in-memory TTL commit-SHA cache
│   │   │   ├── developer_profile.py# Configurable architect profile loader
│   │   │   ├── devops_auditor.py   # 9-control DevOps readiness scorer
│   │   │   ├── file_filter.py      # Noise filter, tree builder & secret redactor
│   │   │   ├── github_client.py    # Async GitHub REST client + 401 token fallback
│   │   │   ├── license_auditor.py  # SPDX classifier & ethical integrity builder
│   │   │   ├── pdf_generator.py    # ReportLab bookmarked PDF compiler
│   │   │   ├── setup_extractor.py  # Manifest & environment prerequisite parser
│   │   │   ├── software_links.py   # Official installer, PyPI/npm & ZIP link mapper
│   │   │   └── telemetry.py        # Thread-safe Prometheus metrics store
│   │   ├── web_ui/                 # Multi-page frontend (home, studio, architecture, about)
│   │   ├── cli.py                  # Offline/remote CLI blueprint exporter
│   │   ├── main.py                 # FastAPI ASGI application
│   │   ├── models.py               # Pydantic data contracts
│   │   └── web_server.py           # Local Flask WSGI launcher
│   ├── tests/test_core.py          # Automated unit & endpoint test suite
│   ├── .dockerignore
│   ├── developer_profile.json
│   ├── Dockerfile
│   ├── pytest.ini
│   └── requirements.txt
├── docs/
│   └── Showcase_and_Resume_Kit.md  # Demo script & resume kit
├── extension/                      # Chrome Extension (Manifest V3)
│   ├── content.js
│   ├── manifest.json
│   ├── popup.html
│   ├── popup.js
│   └── README.md
├── docker-compose.yml
├── render.yaml
└── README.md
```

---

## Local Setup & Usage

### 1. Run Locally with Python

```powershell
cd backend
pip install -r requirements.txt
pytest -v
uvicorn app.main:app --reload
```

*(Or launch with the local Flask wrapper via `python -m app.web_server`.)*

Open **`http://127.0.0.1:8000`** (or **`http://127.0.0.1:8000/docs`** for FastAPI Swagger UI).

### 2. Run via CLI (Offline or Remote)

```powershell
cd backend
python -m app.cli https://github.com/fastapi/fastapi --format pdf --out fastapi_blueprint.pdf
python -m app.cli .. --format pdf --out local_blueprint.pdf
```

### 3. Run Full Stack with Docker Compose (RepoAtlas + Redis)

```bash
docker compose up --build
```

### 4. Load the Chrome Extension (Manifest V3)

1. Open `chrome://extensions` and enable **Developer mode**.
2. Click **Load unpacked** and select the `extension/` directory.
3. Click the **RepoAtlas** icon, set the server URL to `https://repoatlas-9mn6.onrender.com` (or `http://127.0.0.1:8000`), and click **Save Server URL**.
4. Visit any public GitHub repository and click **RepoAtlas Blueprint**.

---

## Optional Environment Variables

| Variable | Purpose | Required? |
| :--- | :--- | :--- |
| `GITHUB_TOKEN` | Raises GitHub REST API rate limit from `60 req/hr` to `5,000 req/hr` for public repos. | Recommended in cloud |
| `REDIS_URL` | Enables distributed Redis caching (falls back to in-memory TTL cache if unset). | Optional |
| `GEMINI_API_KEY` | Enables `gemini-2.5-flash` prose in AI & Viva Prep mode. | Optional |
| `GROQ_API_KEY` | Enables `llama-3.3-70b-versatile` prose in AI & Viva Prep mode. | Optional |

---

## About the Architect

**Dudekula Rehaman**  
*Software Architect & Full-Stack Developer*  
B.Tech in Computer Science & Engineering · Lovely Professional University

- **GitHub:** [github.com/dudekularehaman2006](https://github.com/dudekularehaman2006)
- **LinkedIn:** [linkedin.com/in/dudekula-rehaman-523788321](https://www.linkedin.com/in/dudekula-rehaman-523788321/)
- **Email:** [rehamandudekula77@gmail.com](mailto:rehamandudekula77@gmail.com)
