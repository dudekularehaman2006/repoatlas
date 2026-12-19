"""Deterministic extractor for stack detection, dependencies, env vars, and run steps."""

from __future__ import annotations

import json
import re
from pathlib import PurePosixPath

from app.models import SetupGuide

_ENV_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=")
_REQ_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+")


def _extract_package_json(raw: str, stack: set[str], deps: dict[str, list[str]], cmds: list[str], prereqs: set[str]) -> None:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return

    stack.add("Node.js / JavaScript")
    prereqs.add("Node.js (LTS recommended) & npm/pnpm/yarn")

    all_deps = list((data.get("dependencies") or {}).keys())
    dev_deps = list((data.get("devDependencies") or {}).keys())
    combined = all_deps + [f"{d} (dev)" for d in dev_deps[:10]]
    if combined:
        deps["node (package.json)"] = combined[:25]

    joined_lower = " ".join(all_deps + dev_deps).lower()
    if "next" in joined_lower:
        stack.add("Next.js")
    elif "react" in joined_lower:
        stack.add("React")
    if "typescript" in joined_lower:
        stack.add("TypeScript")
    if "express" in joined_lower:
        stack.add("Express.js")
    if "tailwindcss" in joined_lower:
        stack.add("Tailwind CSS")

    cmds.append("npm install")
    scripts = data.get("scripts") or {}
    for key in ("dev", "start", "build"):
        if key in scripts:
            cmds.append(f"npm run {key}  # -> {scripts[key]}")


def _extract_requirements_txt(raw: str, stack: set[str], deps: dict[str, list[str]], cmds: list[str], prereqs: set[str]) -> None:
    stack.add("Python")
    prereqs.add("Python 3.10+ & pip")

    pkgs: list[str] = []
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("-"):
            continue
        match = _REQ_NAME_RE.match(stripped)
        if match:
            pkgs.append(stripped)

    if pkgs:
        deps["python (requirements.txt)"] = pkgs[:30]
        lower_pkgs = " ".join(pkgs).lower()
        if "fastapi" in lower_pkgs:
            stack.add("FastAPI")
        if "django" in lower_pkgs:
            stack.add("Django")
        if "flask" in lower_pkgs:
            stack.add("Flask")
        if "torch" in lower_pkgs or "tensorflow" in lower_pkgs:
            stack.add("ML / Deep Learning")

    cmds.append("python -m venv .venv && pip install -r requirements.txt")


def _extract_pyproject_toml(raw: str, stack: set[str], deps: dict[str, list[str]], prereqs: set[str]) -> None:
    stack.add("Python (pyproject.toml)")
    prereqs.add("Python 3.10+ (pip / Poetry / uv)")
    lower = raw.lower()
    if "fastapi" in lower:
        stack.add("FastAPI")
    if "django" in lower:
        stack.add("Django")
    if "poetry" in lower:
        deps.setdefault("python (pyproject.toml)", []).append("Managed with Poetry")


def _extract_env_example(raw: str, env_vars: set[str]) -> None:
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _ENV_KEY_RE.match(stripped)
        if match:
            env_vars.add(match.group(1))


def _extract_dockerfile(raw: str, stack: set[str], prereqs: set[str], cmds: list[str]) -> None:
    stack.add("Docker")
    prereqs.add("Docker Desktop / Docker Engine")
    for line in raw.splitlines():
        up = line.strip().upper()
        if up.startswith("EXPOSE "):
            ports = line.strip()[7:].strip()
            prereqs.add(f"Container exposes port(s): {ports}")
    cmds.append("docker build -t app-preview . && docker run --rm app-preview")


def extract_setup_guide(files_content: dict[str, str], primary_language: str | None) -> SetupGuide:
    """Analyze repository manifest and config files into a structured SetupGuide."""
    stack: set[str] = set()
    if primary_language:
        stack.add(primary_language)

    prereqs: set[str] = {"Git"}
    deps: dict[str, list[str]] = {}
    env_vars: set[str] = set()
    cmds: list[str] = []

    for path, content in files_content.items():
        name = PurePosixPath(path).name.lower()
        if name == "package.json":
            _extract_package_json(content, stack, deps, cmds, prereqs)
        elif name == "requirements.txt":
            _extract_requirements_txt(content, stack, deps, cmds, prereqs)
        elif name == "pyproject.toml":
            _extract_pyproject_toml(content, stack, deps, prereqs)
        elif name == "pom.xml":
            stack.add("Java (Maven)")
            prereqs.add("JDK 17+ & Apache Maven")
            cmds.append("mvn clean install")
        elif name in {".env.example", ".env.sample"}:
            _extract_env_example(content, env_vars)
        elif name == "dockerfile":
            _extract_dockerfile(content, stack, prereqs, cmds)
        elif name in {"docker-compose.yml", "docker-compose.yaml"}:
            stack.add("Docker Compose")
            prereqs.add("Docker Compose")
            cmds.append("docker compose up --build")

    if not cmds:
        cmds.append("Inspect README.md or main entry file for custom launch commands.")

    # Preserve insertion order while deduplicating commands.
    unique_cmds = list(dict.fromkeys(cmds))

    return SetupGuide(
        detected_stack=sorted(stack),
        prerequisites=sorted(prereqs),
        dependencies=deps,
        env_variables=sorted(env_vars),
        run_commands=unique_cmds,
    )
