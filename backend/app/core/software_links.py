"""Maps detected software runtimes, packages, and repo files to clickable download URLs."""

from __future__ import annotations

import re

from app.models import DownloadLink, RepoSummary, SetupGuide

_RUNTIME_LINKS: dict[str, tuple[str, str, str]] = {
    "Python": ("Python Official Installer", "https://www.python.org/downloads/", "Runtime"),
    "Node.js / JavaScript": ("Node.js LTS Installer", "https://nodejs.org/en/download", "Runtime"),
    "Docker": ("Docker Desktop", "https://www.docker.com/products/docker-desktop/", "Container"),
    "Docker Compose": ("Docker Compose Docs", "https://docs.docker.com/compose/install/", "Container"),
    "Java (Maven)": ("Eclipse Temurin JDK & Maven", "https://adoptium.net/", "Runtime"),
    "Git": ("Git Official Download", "https://git-scm.com/downloads", "VCS"),
}

_PKG_CLEAN_RE = re.compile(r"^[A-Za-z0-9_.-]+")


def build_download_links(
    repo: RepoSummary,
    setup_guide: SetupGuide,
    file_paths: list[str],
) -> list[DownloadLink]:
    """Build clickable links for repo archive, required software runtimes, packages, and files."""
    links: list[DownloadLink] = []

    is_github = repo.html_url.startswith("https://github.com/")
    if is_github:
        zip_url = f"{repo.html_url}/archive/refs/heads/{repo.default_branch}.zip"
        links.append(
            DownloadLink(
                label=f"Download Entire Repository ZIP ({repo.default_branch})",
                category="Repository Archive",
                url=zip_url,
            )
        )
        links.append(
            DownloadLink(
                label=f"Clone via GitHub Repository Page ({repo.full_name})",
                category="Repository Home",
                url=repo.html_url,
            )
        )

    seen_urls: set[str] = {l.url for l in links}

    # Software / runtime installers
    for item in setup_guide.detected_stack + setup_guide.prerequisites:
        for key, (label, url, cat) in _RUNTIME_LINKS.items():
            if key.lower() in item.lower() and url not in seen_urls:
                seen_urls.add(url)
                links.append(DownloadLink(label=label, category=cat, url=url))

    # Top package registry links (PyPI / npm)
    for manifest, pkgs in setup_guide.dependencies.items():
        is_pypi = "python" in manifest.lower()
        is_npm = "node" in manifest.lower()
        for raw_pkg in pkgs[:8]:
            clean = raw_pkg.replace(" (dev)", "").strip()
            match = _PKG_CLEAN_RE.match(clean)
            if not match:
                continue
            pkg_name = match.group(0)
            if is_pypi:
                url = f"https://pypi.org/project/{pkg_name}/"
                cat = "PyPI Package"
            elif is_npm:
                url = f"https://www.npmjs.com/package/{pkg_name}"
                cat = "npm Package"
            else:
                continue
            if url not in seen_urls:
                seen_urls.add(url)
                links.append(DownloadLink(label=pkg_name, category=cat, url=url))

    # Per-file GitHub raw download links (only for remote GitHub repos)
    if is_github:
        for path in file_paths[:12]:
            raw_url = f"https://raw.githubusercontent.com/{repo.full_name}/{repo.commit_sha}/{path}"
            if raw_url not in seen_urls:
                seen_urls.add(raw_url)
                links.append(
                    DownloadLink(
                        label=f"Download {path}",
                        category="Source File (Raw)",
                        url=raw_url,
                    )
                )

    return links
