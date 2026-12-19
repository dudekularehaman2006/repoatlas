"""Async GitHub REST client with strict URL validation and rate-limit safety."""

from __future__ import annotations

import base64
import os
import re
from urllib.parse import urlparse

import httpx

from app.models import RepoSummary

GITHUB_API_BASE = "https://api.github.com"
_OWNER_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


class GitHubClientError(Exception):
    """Raised when a GitHub URL is invalid or an API request fails."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def parse_github_repo_url(repo_url: str) -> tuple[str, str]:
    """Validate and extract (owner, repo) from a public GitHub URL.

    Rejects non-GitHub hosts to prevent SSRF attacks.
    """
    raw = repo_url.strip()
    if not raw.startswith(("http://", "https://")):
        raw = f"https://{raw}"

    parsed = urlparse(raw)
    if parsed.hostname not in {"github.com", "www.github.com"}:
        raise GitHubClientError("Only public github.com repository URLs are supported.", 400)

    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        raise GitHubClientError("URL must include both owner and repository name.", 400)

    owner = parts[0]
    repo = parts[1].removesuffix(".git")
    if not (_OWNER_REPO_RE.match(owner) and _OWNER_REPO_RE.match(repo)):
        raise GitHubClientError("Invalid GitHub owner or repository name.", 400)

    return owner, repo


def _build_headers(include_auth: bool = True) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "RepoAtlas/0.1",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if include_auth:
        token = os.getenv("GITHUB_TOKEN", "").strip().strip('"').strip("'")
        if token and token.lower() not in {"none", "null", "undefined"} and len(token) >= 10:
            headers["Authorization"] = f"Bearer {token}"
    return headers


async def _github_get(
    client: httpx.AsyncClient,
    url: str,
    params: dict | None = None,
) -> httpx.Response:
    """Perform GET with automatic unauthenticated retry if a configured token returns 401."""
    resp = await client.get(url, params=params, headers=_build_headers(include_auth=True))
    if resp.status_code == 401 and "Authorization" in resp.request.headers:
        resp = await client.get(url, params=params, headers=_build_headers(include_auth=False))
    return resp


def _handle_github_error(response: httpx.Response, context: str) -> None:
    if response.status_code == 404:
        raise GitHubClientError(f"{context} not found or is private.", 404)
    if response.status_code in {403, 429}:
        remaining = response.headers.get("X-RateLimit-Remaining", "unknown")
        raise GitHubClientError(
            f"GitHub API rate limit reached (remaining: {remaining}). Set GITHUB_TOKEN to raise limits to 5,000 req/hr.",
            429,
        )
    if response.status_code >= 400:
        raise GitHubClientError(
            f"GitHub API error ({response.status_code}) while fetching {context}.",
            502,
        )


async def list_user_public_repos(
    username: str,
    limit: int = 20,
    language: str | None = None,
) -> list[dict]:
    """List public repositories for a GitHub username."""
    clean_user = username.strip()
    if not _OWNER_REPO_RE.match(clean_user):
        raise GitHubClientError("Invalid GitHub username.", 400)

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await _github_get(
            client,
            f"{GITHUB_API_BASE}/users/{clean_user}/repos",
            params={"type": "owner", "sort": "updated", "per_page": min(limit, 50)},
        )
        _handle_github_error(resp, f"user '{clean_user}'")
        repos = resp.json()

    results = []
    for r in repos:
        if r.get("private"):
            continue
        lang = r.get("language")
        if language and (not lang or lang.lower() != language.lower()):
            continue
        license_info = r.get("license") or {}
        results.append(
            {
                "name": r["name"],
                "full_name": r["full_name"],
                "description": r.get("description"),
                "html_url": r["html_url"],
                "stars": r.get("stargazers_count", 0),
                "forks": r.get("forks_count", 0),
                "language": lang,
                "spdx_id": license_info.get("spdx_id"),
                "updated_at": r.get("updated_at"),
            }
        )
    return results


async def fetch_repo_snapshot(owner: str, repo: str) -> tuple[RepoSummary, list[dict]]:
    """Fetch repository metadata, latest commit SHA, and recursive git tree."""
    async with httpx.AsyncClient(timeout=20.0) as client:
        repo_resp = await _github_get(client, f"{GITHUB_API_BASE}/repos/{owner}/{repo}")
        _handle_github_error(repo_resp, f"repository '{owner}/{repo}'")
        data = repo_resp.json()

        default_branch = data.get("default_branch", "main")
        commit_resp = await _github_get(
            client,
            f"{GITHUB_API_BASE}/repos/{owner}/{repo}/commits/{default_branch}",
        )
        _handle_github_error(commit_resp, f"branch '{default_branch}'")
        commit_sha = commit_resp.json()["sha"]

        tree_resp = await _github_get(
            client,
            f"{GITHUB_API_BASE}/repos/{owner}/{repo}/git/trees/{commit_sha}",
            params={"recursive": "1"},
        )
        _handle_github_error(tree_resp, "repository file tree")
        tree_items = tree_resp.json().get("tree", [])

    license_info = data.get("license") or {}
    summary = RepoSummary(
        owner=owner,
        name=data["name"],
        full_name=data["full_name"],
        description=data.get("description"),
        html_url=data["html_url"],
        default_branch=default_branch,
        commit_sha=commit_sha,
        stars=data.get("stargazers_count", 0),
        forks=data.get("forks_count", 0),
        primary_language=data.get("language"),
        spdx_id=license_info.get("spdx_id"),
    )
    return summary, tree_items


async def fetch_files_content(
    owner: str,
    repo: str,
    commit_sha: str,
    paths: list[str],
    max_file_bytes: int = 120_000,
) -> dict[str, str]:
    """Download text content for selected repository paths concurrently."""
    if not paths:
        return {}

    async with httpx.AsyncClient(timeout=20.0) as client:
        async def _get_one(path: str) -> tuple[str, str | None]:
            resp = await _github_get(
                client,
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{path}",
                params={"ref": commit_sha},
            )
            if resp.status_code != 200:
                return path, None
            payload = resp.json()
            if isinstance(payload, list):
                return path, None
            size = payload.get("size", 0)
            if size > max_file_bytes:
                return path, None
            if payload.get("encoding") == "base64" and payload.get("content"):
                try:
                    raw_bytes = base64.b64decode(payload["content"])
                    return path, raw_bytes.decode("utf-8", errors="replace")
                except Exception:
                    return path, None
            return path, None

        import asyncio

        results = await asyncio.gather(*(_get_one(p) for p in paths))
    return {path: text for path, text in results if text is not None}
