# RepoAtlas — Launch, Demo & Resume Kit

## 1. Push to GitHub & Trigger CI/CD (PowerShell)

First, set your real social links in `backend/developer_profile.json`, then run:

```powershell
cd C:\Users\reham\.gemini\antigravity\scratch\repoatlas
git init
git add .
git commit -m "feat: RepoAtlas AST analyzer, DevOps scorecard, bookmarked PDF & Chrome extension"
git branch -M main
git remote add origin https://github.com/dudekularehaman2006/repoatlas.git
git push -u origin main
```

Once pushed:
1. Open the **Actions** tab on your GitHub repository to watch **RepoAtlas CI** (`.github/workflows/ci.yml`) run `compileall`, `pytest -v`, and the multi-stage `docker build` check.
2. To deploy live for ₹0, connect your GitHub repo on **Render.com** → **New +** → **Blueprint** (Render automatically reads `render.yaml` and deploys `backend/Dockerfile` with `/health`).
3. Optional: Set `GITHUB_TOKEN` (fine-grained public-repo read token) and `GEMINI_API_KEY` or `GROQ_API_KEY` in Render environment variables.

---

## 2. Resume-Ready Project Entry

**RepoAtlas** — *Automated Repository Documentation, AST Dependency Graph, Ethical Learning & DevOps Readiness Platform*  
**Stack:** Python, FastAPI, AST Analysis, ReportLab, Redis, Docker, GitHub Actions, Prometheus, Chrome Extension (Manifest V3)

- Built a static code-analysis and documentation engine that parses public GitHub repositories via AST and manifest inspection to auto-generate clickable, bookmarked PDF dossiers, sectioned HTML explorers, and Markdown blueprints.
- Engineered an **SPDX License & Secret-Redaction pipeline** that classifies repository reuse rights (`MIT`, `Apache-2.0`, `GPL-3.0`, `NONE`), embeds non-plagiarism attribution notices, and masks accidentally committed API keys/tokens before rendering.
- Implemented a **9-control DevOps Readiness Auditor** (CI/CD, Docker, Compose, IaC, tests, secret hygiene), commit-SHA caching (Redis + in-memory TTL fallback), and Prometheus `/metrics` + `/health/ready` observability probes.
- Packaged a multi-stage non-root Docker image, GitHub Actions CI/CD workflow, and a Manifest V3 Chrome Extension injecting a 1-click export trigger directly onto GitHub repository pages.

*(Tip: Benchmark cold vs. cached `/api/analyze` latency using the `X-Process-Time-Ms` response header so you can cite your exact observed numbers in interviews!)*

---

## 3. 2-Minute Live Demo & Viva Walkthrough Script

1. **0:00 – 0:25 | The Problem & Landing Page (`/`):**  
   *"When students or engineers open an unfamiliar GitHub project, they waste time cloning dependencies, guessing `.env` setup, or risking plagiarism by ignoring the `LICENSE`. RepoAtlas solves this deterministically."*
2. **0:25 – 1:10 | Live Analysis & Sectioned Explorer (`/studio`):**  
   - Paste a GitHub URL (or open **Local Folder `..`** if demoing offline) and click **Generate Blueprint**.  
   - Walk cleanly through the tabs: **1. License & Ethics** (SPDX enforcement), **2. Software & Links** (clickable official installers + repo ZIP), **4. AST Architecture** (Mermaid dependency graph), **5. DevOps Readiness** (show the `90+/100 Grade A` scorecard), **7. Code Explorer** (2-pane non-scrolling viewer), and **8. AI & Viva Prep** (5 tailored interview questions).
3. **1:10 – 1:40 | Bookmarked PDF Dossier:**  
   - Click **Download Clickable PDF** and open it. Click an item in the **Table of Contents** to demonstrate internal PDF bookmarks jumping straight to that section, then hover/click a software installer or GitHub source link inside a boxed file card.
4. **1:40 – 2:00 | DevOps & Observability (`/architecture` + `.github/workflows/ci.yml`):**  
   - Show live `/metrics` (Prometheus OpenMetrics), `/health/ready`, multi-stage non-root `Dockerfile`, `docker-compose.yml` with Redis 7, and the Chrome Extension button on GitHub.
