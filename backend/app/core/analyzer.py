"""Shared analysis orchestrator with commit-SHA caching, telemetry, and DevOps auditing."""

from __future__ import annotations

import time
from pathlib import Path, PurePosixPath

from app.core.ai_explainer import generate_ai_insights
from app.core.ast_mapper import build_architecture_graph
from app.core.blueprint_builder import render_html_report, render_markdown_report
from app.core.cache import blueprint_cache
from app.core.developer_profile import get_developer_profile
from app.core.devops_auditor import audit_devops_readiness
from app.core.file_filter import (
    build_folder_tree,
    detect_language,
    filter_and_select_paths,
    redact_secrets,
)
from app.core.github_client import fetch_files_content, fetch_repo_snapshot, parse_github_repo_url
from app.core.license_auditor import audit_license
from app.core.setup_extractor import extract_setup_guide
from app.core.software_links import build_download_links
from app.core.telemetry import telemetry
from app.models import AnnotatedFile, BlueprintResponse, DeveloperProfile, RepoSummary


def _assemble_blueprint(
    repo_summary: RepoSummary,
    kept_blobs: list[dict],
    config_paths: list[str],
    source_paths: list[str],
    skipped_count: int,
    raw_files: dict[str, str],
    include_code: bool,
    developer_override: DeveloperProfile | None = None,
    enable_ai: bool = False,
    ai_provider: str = "auto",
    ai_api_key: str | None = None,
) -> BlueprintResponse:
    developer = get_developer_profile(developer_override)
    license_text = next(
        (
            text
            for path, text in raw_files.items()
            if PurePosixPath(path).name.lower() in {"license", "license.md", "license.txt"}
        ),
        None,
    )
    license_audit = audit_license(
        spdx_id=repo_summary.spdx_id,
        license_text=license_text,
        repo_full_name=repo_summary.full_name,
        commit_sha=repo_summary.commit_sha,
    )
    setup_guide = extract_setup_guide(raw_files, repo_summary.primary_language)
    architecture = build_architecture_graph(raw_files)
    all_kept_paths = [blob["path"] for blob in kept_blobs]
    folder_tree = build_folder_tree(all_kept_paths)

    is_github = repo_summary.html_url.startswith("https://github.com/")
    redacted_total = 0
    key_files: list[AnnotatedFile] = []

    # Scan config files too so secret counts reflect credentials in manifests/env files.
    for cfg_path in config_paths:
        if cfg_path in raw_files:
            _, cfg_redactions = redact_secrets(raw_files[cfg_path])
            redacted_total += cfg_redactions

    if include_code:
        readme_paths = [
            p for p in config_paths if PurePosixPath(p).name.lower() == "readme.md" and p in raw_files
        ]
        ordered_paths = [p for p in source_paths if p in raw_files]
        for path in readme_paths + ordered_paths:
            cleaned_text, count = redact_secrets(raw_files[path])
            redacted_total += count
            view_url = (
                f"https://github.com/{repo_summary.full_name}/blob/{repo_summary.commit_sha}/{path}"
                if is_github
                else None
            )
            raw_url = (
                f"https://raw.githubusercontent.com/{repo_summary.full_name}/{repo_summary.commit_sha}/{path}"
                if is_github
                else None
            )
            key_files.append(
                AnnotatedFile(
                    path=path,
                    size_bytes=len(raw_files[path].encode("utf-8")),
                    language=detect_language(path),
                    redacted_secrets_count=count,
                    view_url=view_url,
                    raw_url=raw_url,
                    content=cleaned_text,
                )
            )

    devops_audit = audit_devops_readiness(all_kept_paths, redacted_total)
    ai_insights = (
        generate_ai_insights(
            repo=repo_summary,
            license_audit=license_audit,
            setup_guide=setup_guide,
            architecture=architecture,
            devops_audit=devops_audit,
            provider=ai_provider,  # type: ignore[arg-type]
            api_key=ai_api_key,
        )
        if enable_ai
        else None
    )
    download_links = build_download_links(
        repo=repo_summary,
        setup_guide=setup_guide,
        file_paths=[af.path for af in key_files],
    )

    markdown_report = render_markdown_report(
        repo=repo_summary,
        license_audit=license_audit,
        setup_guide=setup_guide,
        architecture=architecture,
        devops_audit=devops_audit,
        download_links=download_links,
        folder_tree=folder_tree,
        key_files=key_files,
        redacted_secrets_total=redacted_total,
        developer=developer,
        ai_insights=ai_insights,
    )

    blueprint = BlueprintResponse(
        repo=repo_summary,
        license_audit=license_audit,
        setup_guide=setup_guide,
        architecture=architecture,
        devops_audit=devops_audit,
        ai_insights=ai_insights,
        download_links=download_links,
        folder_tree=folder_tree,
        total_files_scanned=len(kept_blobs),
        skipped_files_count=skipped_count,
        redacted_secrets_total=redacted_total,
        key_files=key_files,
        developer=developer,
        markdown_report=markdown_report,
    )
    blueprint.html_report = render_html_report(blueprint)
    return blueprint


async def analyze_github_repo(
    repo_url: str,
    include_code: bool = True,
    max_files: int = 12,
    developer: DeveloperProfile | None = None,
    enable_ai: bool = False,
    ai_provider: str = "auto",
    ai_api_key: str | None = None,
) -> BlueprintResponse:
    """Analyze a public GitHub repository URL with commit-SHA caching."""
    t0 = time.perf_counter()
    owner, repo_name = parse_github_repo_url(repo_url)
    repo_summary, tree_items = await fetch_repo_snapshot(owner, repo_name)

    dev_sig = (developer.name if developer else "default")
    cache_key = f"bp:{owner}/{repo_name}:{repo_summary.commit_sha}:{int(include_code)}:{max_files}:{dev_sig}:{int(enable_ai)}"
    cached_json = None if ai_api_key else blueprint_cache.get(cache_key)
    if cached_json:
        bp = BlueprintResponse.model_validate_json(cached_json)
        bp.cache_hit = True
        telemetry.record_analysis((time.perf_counter() - t0) * 1000, cache_hit=True, redacted_secrets=0)
        return bp

    kept_blobs, config_paths, source_paths, skipped_count = filter_and_select_paths(
        tree_items,
        max_source_files=max_files if include_code else 0,
    )
    paths_to_fetch = list(dict.fromkeys(config_paths + source_paths))
    raw_files = await fetch_files_content(
        owner=owner,
        repo=repo_name,
        commit_sha=repo_summary.commit_sha,
        paths=paths_to_fetch,
    )
    bp = _assemble_blueprint(
        repo_summary=repo_summary,
        kept_blobs=kept_blobs,
        config_paths=config_paths,
        source_paths=source_paths,
        skipped_count=skipped_count,
        raw_files=raw_files,
        include_code=include_code,
        developer_override=developer,
        enable_ai=enable_ai,
        ai_provider=ai_provider,
        ai_api_key=ai_api_key,
    )
    if not ai_api_key:
        blueprint_cache.set(cache_key, bp.model_dump_json())
    telemetry.record_analysis((time.perf_counter() - t0) * 1000, cache_hit=False, redacted_secrets=bp.redacted_secrets_total)
    return bp


def analyze_local_repo(
    local_path: str,
    include_code: bool = True,
    max_files: int = 12,
    developer: DeveloperProfile | None = None,
    enable_ai: bool = False,
    ai_provider: str = "auto",
    ai_api_key: str | None = None,
) -> BlueprintResponse:
    """Analyze a local project directory (works completely offline)."""
    t0 = time.perf_counter()
    root = Path(local_path).resolve()
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"Directory not found: {root}")

    tree_items: list[dict] = []
    for file_path in root.rglob("*"):
        if not file_path.is_file():
            continue
        rel = file_path.relative_to(root).as_posix()
        tree_items.append({"type": "blob", "path": rel, "size": file_path.stat().st_size})

    kept_blobs, config_paths, source_paths, skipped_count = filter_and_select_paths(
        tree_items,
        max_source_files=max_files if include_code else 0,
    )

    paths_to_read = list(dict.fromkeys(config_paths + source_paths))
    raw_files: dict[str, str] = {}
    for rel in paths_to_read:
        target = root / rel
        if target.stat().st_size <= 120_000:
            raw_files[rel] = target.read_text(encoding="utf-8", errors="replace")

    repo_summary = RepoSummary(
        owner="local",
        name=root.name,
        full_name=f"local/{root.name}",
        description="Local repository snapshot analyzed offline via RepoAtlas.",
        html_url=f"file:///{root.as_posix()}",
        default_branch="local",
        commit_sha="0000000",
        primary_language=None,
    )
    bp = _assemble_blueprint(
        repo_summary=repo_summary,
        kept_blobs=kept_blobs,
        config_paths=config_paths,
        source_paths=source_paths,
        skipped_count=skipped_count,
        raw_files=raw_files,
        include_code=include_code,
        developer_override=developer,
        enable_ai=enable_ai,
        ai_provider=ai_provider,
        ai_api_key=ai_api_key,
    )
    telemetry.record_analysis((time.perf_counter() - t0) * 1000, cache_hit=False, redacted_secrets=bp.redacted_secrets_total)
    return bp
