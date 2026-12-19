"""Optional grounded AI architecture explainer and viva-question generator (Gemini / Groq + deterministic fallback)."""

from __future__ import annotations

import json
import os
from typing import Literal

from app.models import (
    AIInsights,
    ArchitectureGraph,
    DevOpsAudit,
    LicenseAudit,
    RepoSummary,
    SetupGuide,
)


def _deterministic_fallback(
    repo: RepoSummary,
    license_audit: LicenseAudit,
    setup_guide: SetupGuide,
    architecture: ArchitectureGraph,
    devops_audit: DevOpsAudit,
    note: str,
) -> AIInsights:
    stack_str = ", ".join(setup_guide.detected_stack) or (repo.primary_language or "multi-language")
    entry_str = ", ".join(architecture.entrypoints[:3]) or "root modules"
    summary = (
        f"{repo.full_name} is built with {stack_str} and currently scores {devops_audit.score}/100 "
        f"(Grade {devops_audit.grade}) on DevOps readiness. Primary execution centers around {entry_str} "
        f"under a {license_audit.spdx_id} ({license_audit.category}) license policy."
    )
    questions = [
        f"How do requests or control flow propagate from {entry_str} across the internal modules?",
        f"What prerequisites and environment variables ({', '.join(setup_guide.env_variables[:4]) or 'runtime configs'}) are critical to boot {repo.name} cleanly?",
        f"Given the {license_audit.spdx_id} license ({license_audit.category}), what attribution or redistribution rules apply before reusing this codebase?",
        f"Which DevOps gaps—such as {devops_audit.recommendations[0]}—would you prioritize before deploying {repo.name} to production?",
        f"How would you scale or add automated testing around the main {stack_str} components?",
    ]
    return AIInsights(
        enabled=True,
        provider_used="deterministic-ast",
        architecture_summary=f"{summary} ({note})",
        viva_questions=questions,
    )


def _build_grounded_prompt(
    repo: RepoSummary,
    license_audit: LicenseAudit,
    setup_guide: SetupGuide,
    architecture: ArchitectureGraph,
    devops_audit: DevOpsAudit,
) -> str:
    payload = {
        "repository": repo.full_name,
        "description": repo.description,
        "license": f"{license_audit.license_name} ({license_audit.spdx_id})",
        "stack": setup_guide.detected_stack,
        "env_variables": setup_guide.env_variables,
        "entrypoints": architecture.entrypoints,
        "routes": architecture.detected_routes[:10],
        "internal_edges_count": len(architecture.edges),
        "devops_score": f"{devops_audit.score}/100 (Grade {devops_audit.grade})",
        "devops_tools": devops_audit.detected_tools,
    }
    return (
        "You are a senior software architect reviewing a repository metadata summary. "
        "Return ONLY valid JSON with two keys: "
        '"architecture_summary" (3-4 concise technical sentences grounded strictly in the provided JSON) and '
        '"viva_questions" (an array of 5 sharp technical interview/viva questions tailored to this repo).\n\n'
        f"Repository Summary JSON:\n{json.dumps(payload, indent=2)}"
    )


def generate_ai_insights(
    repo: RepoSummary,
    license_audit: LicenseAudit,
    setup_guide: SetupGuide,
    architecture: ArchitectureGraph,
    devops_audit: DevOpsAudit,
    provider: Literal["auto", "gemini", "groq"] = "auto",
    api_key: str | None = None,
) -> AIInsights:
    """Generate plain-English architecture summary and 5 viva questions from extracted AST metadata."""
    prompt = _build_grounded_prompt(repo, license_audit, setup_guide, architecture, devops_audit)
    gemini_key = (api_key if provider == "gemini" else None) or os.getenv("GEMINI_API_KEY", "").strip()
    groq_key = (api_key if provider == "groq" else None) or os.getenv("GROQ_API_KEY", "").strip()

    if provider == "auto" and api_key:
        if api_key.startswith("gsk_"):
            groq_key = api_key
        else:
            gemini_key = api_key

    # Try Gemini (google-genai)
    if provider in {"auto", "gemini"} and gemini_key:
        try:
            from google import genai  # type: ignore

            client = genai.Client(api_key=gemini_key)
            resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
            raw = (resp.text or "").strip().strip("`")
            if raw.startswith("json"):
                raw = raw[4:].strip()
            parsed = json.loads(raw)
            return AIInsights(
                enabled=True,
                provider_used="gemini-2.5-flash",
                architecture_summary=str(parsed.get("architecture_summary", "")),
                viva_questions=[str(q) for q in parsed.get("viva_questions", [])[:5]],
            )
        except Exception as exc:
            if provider == "gemini":
                return _deterministic_fallback(
                    repo, license_audit, setup_guide, architecture, devops_audit,
                    f"Gemini fallback: {exc}",
                )

    # Try Groq
    if provider in {"auto", "groq"} and groq_key:
        try:
            from groq import Groq  # type: ignore

            client = Groq(api_key=groq_key)
            chat = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
            )
            raw = (chat.choices[0].message.content or "").strip().strip("`")
            if raw.startswith("json"):
                raw = raw[4:].strip()
            parsed = json.loads(raw)
            return AIInsights(
                enabled=True,
                provider_used="groq-llama-3.3-70b",
                architecture_summary=str(parsed.get("architecture_summary", "")),
                viva_questions=[str(q) for q in parsed.get("viva_questions", [])[:5]],
            )
        except Exception as exc:
            return _deterministic_fallback(
                repo, license_audit, setup_guide, architecture, devops_audit,
                f"Groq fallback: {exc}",
            )

    return _deterministic_fallback(
        repo,
        license_audit,
        setup_guide,
        architecture,
        devops_audit,
        "Deterministic mode — add GEMINI_API_KEY or GROQ_API_KEY for LLM prose",
    )
