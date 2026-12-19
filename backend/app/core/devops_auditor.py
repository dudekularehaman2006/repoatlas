"""DevOps, CI/CD, Containerization & IaC readiness auditor for analyzed repositories."""

from __future__ import annotations

from pathlib import PurePosixPath

from app.models import DevOpsAudit, DevOpsCheck


def audit_devops_readiness(all_paths: list[str], redacted_secrets_total: int) -> DevOpsAudit:
    """Evaluate a repository's DevOps maturity across CI/CD, containers, IaC, tests, and hygiene."""
    lower_paths = [p.lower() for p in all_paths]
    names = {PurePosixPath(p).name.lower() for p in all_paths}

    has_dockerfile = any(n == "dockerfile" or n.startswith("dockerfile.") for n in names)
    has_dockerignore = ".dockerignore" in names
    has_compose = any(n in {"docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"} for n in names)
    has_ci = any(
        p.startswith(".github/workflows/") and p.endswith((".yml", ".yaml"))
        for p in lower_paths
    ) or ".gitlab-ci.yml" in names or "jenkinsfile" in names
    has_iac = any(
        p.endswith(".tf") or n == "chart.yaml" or "k8s/" in p or "kubernetes/" in p or n == "render.yaml"
        for p, n in zip(lower_paths, (PurePosixPath(x).name.lower() for x in all_paths))
    )
    has_tests = any(
        "/tests/" in f"/{p}" or p.startswith("tests/") or "/test_" in f"/{p}" or ".test." in p or ".spec." in p
        for p in lower_paths
    )
    has_automation = any(n in {"makefile", "justfile", "taskfile.yml"} for n in names) or any(
        p.endswith(".ps1") or p.endswith(".sh") for p in lower_paths
    )
    has_hygiene = ".gitignore" in names and any(n in {".env.example", ".env.sample"} for n in names)
    no_leaked_secrets = redacted_secrets_total == 0

    checks = [
        DevOpsCheck(name="CI/CD Pipeline", passed=has_ci, weight=20, detail="GitHub Actions / GitLab CI / Jenkinsfile"),
        DevOpsCheck(name="Containerization (Dockerfile)", passed=has_dockerfile, weight=15, detail="Reproducible container image"),
        DevOpsCheck(name="Multi-Service Compose", passed=has_compose, weight=10, detail="docker-compose / compose YAML"),
        DevOpsCheck(name="Docker Context Hygiene (.dockerignore)", passed=has_dockerignore, weight=5, detail="Excludes local artifacts from builds"),
        DevOpsCheck(name="Automated Test Suite", passed=has_tests, weight=20, detail="Automated unit or integration tests"),
        DevOpsCheck(name="IaC / Cloud Manifests", passed=has_iac, weight=10, detail="Terraform / Kubernetes / Helm / Render"),
        DevOpsCheck(name="Task Automation / Scripts", passed=has_automation, weight=5, detail="Makefile / shell / PowerShell scripts"),
        DevOpsCheck(name="Environment & Git Hygiene", passed=has_hygiene, weight=5, detail=".gitignore + .env.example template"),
        DevOpsCheck(name="Zero Exposed Secrets", passed=no_leaked_secrets, weight=10, detail="No hardcoded API keys/tokens detected"),
    ]

    score = sum(c.weight for c in checks if c.passed)
    grade = "A" if score >= 85 else "B" if score >= 65 else "C" if score >= 45 else "D"

    tools: list[str] = []
    if has_dockerfile:
        tools.append("Docker")
    if has_compose:
        tools.append("Docker Compose")
    if any(p.startswith(".github/workflows/") for p in lower_paths):
        tools.append("GitHub Actions")
    if ".gitlab-ci.yml" in names:
        tools.append("GitLab CI")
    if "jenkinsfile" in names:
        tools.append("Jenkins")
    if any(p.endswith(".tf") for p in lower_paths):
        tools.append("Terraform")
    if any(PurePosixPath(p).name.lower() == "chart.yaml" or "k8s/" in p or "kubernetes/" in p for p in lower_paths):
        tools.append("Kubernetes / Helm")
    if "render.yaml" in names:
        tools.append("Render IaC")
    if has_tests:
        tools.append("Automated Testing")

    recs: list[str] = []
    if not has_ci:
        recs.append("Add a GitHub Actions workflow (.github/workflows/ci.yml) to run tests and builds on every push.")
    if not has_dockerfile:
        recs.append("Add a multi-stage Dockerfile with a non-root user for consistent deployment.")
    if has_dockerfile and not has_dockerignore:
        recs.append("Add a .dockerignore file to keep .venv, node_modules, and secrets out of image layers.")
    if not has_tests:
        recs.append("Create a tests/ suite so CI can gate pull requests automatically.")
    if not no_leaked_secrets:
        recs.append(f"Rotate and remove {redacted_secrets_total} hardcoded secret(s) detected during scanning.")
    if not has_iac:
        recs.append("Add Infrastructure-as-Code manifests (Terraform, Kubernetes, or render.yaml) for repeatable cloud provisioning.")

    return DevOpsAudit(
        score=score,
        grade=grade,
        detected_tools=tools,
        checks=checks,
        recommendations=recs or ["Strong DevOps baseline detected across CI/CD, containers, testing, and security hygiene."],
    )
