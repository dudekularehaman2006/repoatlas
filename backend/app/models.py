"""Pydantic schemas for RepoAtlas requests, analysis results, and exports."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class DeveloperProfile(BaseModel):
    """Architect/developer profile shown on the website and PDF colophon."""

    name: str = "Dudekula Rehaman"
    role: str = "Software Architect & Full-Stack Developer"
    degree: str = "B.Tech in Computer Science & Engineering"
    university: str = "Lovely Professional University"
    bio: str = "Building developer tooling, static analysis pipelines, DevOps automation, and ethical open-source software."
    skills: list[str] = Field(default_factory=lambda: ["Python", "FastAPI", "TypeScript", "AST Analysis", "ReportLab PDF", "Docker"])
    github_url: str = "https://github.com/dudekularehaman2006"
    linkedin_url: str = "https://www.linkedin.com/in/dudekula-rehaman-523788321/"
    email: str = "rehamandudekula77@gmail.com"


class AnalyzeRequest(BaseModel):
    """Input payload for generating a repository study blueprint."""

    repo_url: str = Field(
        ...,
        description="Public GitHub repository URL, e.g. https://github.com/fastapi/fastapi",
    )
    include_code: bool = Field(
        default=True,
        description="Include key source file snippets in the generated blueprint.",
    )
    max_files: int = Field(
        default=12,
        ge=1,
        le=30,
        description="Maximum number of high-signal source files to include.",
    )
    output_format: Literal["json", "markdown", "html", "pdf"] = Field(
        default="json",
        description="Response format for the generated blueprint.",
    )
    enable_ai: bool = Field(default=False, description="Generate AI/grounded architecture summary & viva questions.")
    ai_provider: Literal["auto", "gemini", "groq"] = Field(default="auto")
    ai_api_key: str | None = Field(default=None, description="Optional user-supplied API key (never stored).")
    developer: DeveloperProfile | None = None


class LocalAnalyzeRequest(BaseModel):
    """Input payload for analyzing a local repository directory."""

    local_path: str = Field(..., description="Local directory path, e.g. ..")
    include_code: bool = Field(default=True)
    max_files: int = Field(default=12, ge=1, le=30)
    output_format: Literal["json", "markdown", "html", "pdf"] = Field(default="json")
    enable_ai: bool = Field(default=False)
    ai_provider: Literal["auto", "gemini", "groq"] = Field(default="auto")
    ai_api_key: str | None = Field(default=None)
    developer: DeveloperProfile | None = None


class RepoSummary(BaseModel):
    """Metadata for a single public GitHub repository."""

    owner: str
    name: str
    full_name: str
    description: str | None = None
    html_url: str
    default_branch: str
    commit_sha: str
    stars: int = 0
    forks: int = 0
    primary_language: str | None = None
    spdx_id: str | None = None


class LicenseAudit(BaseModel):
    """Ethical and legal usage summary derived from repository license metadata."""

    spdx_id: str
    license_name: str
    category: Literal["permissive", "copyleft", "unlicensed", "custom"]
    permissions: list[str]
    conditions: list[str]
    limitations: list[str]
    ethical_notice: str


class SetupGuide(BaseModel):
    """Extracted runtime, dependencies, environment keys, and run commands."""

    detected_stack: list[str]
    prerequisites: list[str]
    dependencies: dict[str, list[str]]
    env_variables: list[str]
    run_commands: list[str]


class AnnotatedFile(BaseModel):
    """A high-signal repository file with secret redaction applied."""

    path: str
    size_bytes: int
    language: str
    redacted_secrets_count: int
    view_url: str | None = None
    raw_url: str | None = None
    content: str


class DownloadLink(BaseModel):
    """Clickable link to download repository archives, runtimes, packages, or raw files."""

    label: str
    category: str
    url: str


class ModuleNode(BaseModel):
    """Parsed code module metadata from AST analysis."""

    path: str
    role: str
    symbols: list[str] = Field(default_factory=list)
    routes: list[str] = Field(default_factory=list)


class ModuleEdge(BaseModel):
    """Directed internal import dependency between two repository files."""

    source: str
    target: str


class ArchitectureGraph(BaseModel):
    """Structured AST dependency map and Mermaid diagram."""

    nodes: list[ModuleNode] = Field(default_factory=list)
    edges: list[ModuleEdge] = Field(default_factory=list)
    entrypoints: list[str] = Field(default_factory=list)
    detected_routes: list[str] = Field(default_factory=list)
    mermaid_diagram: str = "flowchart LR"


class DevOpsCheck(BaseModel):
    """Single DevOps / CI-CD / Security hygiene check result."""

    name: str
    passed: bool
    weight: int
    detail: str


class DevOpsAudit(BaseModel):
    """DevOps maturity scorecard for an analyzed repository."""

    score: int
    grade: str
    detected_tools: list[str] = Field(default_factory=list)
    checks: list[DevOpsCheck] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class AIInsights(BaseModel):
    """Grounded architectural explanation and viva/interview preparation questions."""

    enabled: bool = False
    provider_used: str = "none"
    architecture_summary: str = ""
    viva_questions: list[str] = Field(default_factory=list)


class BlueprintResponse(BaseModel):
    """Complete structured study blueprint returned by RepoAtlas."""

    repo: RepoSummary
    license_audit: LicenseAudit
    setup_guide: SetupGuide
    architecture: ArchitectureGraph
    devops_audit: DevOpsAudit
    ai_insights: AIInsights | None = None
    download_links: list[DownloadLink] = Field(default_factory=list)
    folder_tree: str
    total_files_scanned: int
    skipped_files_count: int
    redacted_secrets_total: int
    cache_hit: bool = False
    key_files: list[AnnotatedFile]
    developer: DeveloperProfile = Field(default_factory=DeveloperProfile)
    markdown_report: str
    html_report: str | None = None
