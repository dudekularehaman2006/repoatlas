"""Smart file filtering, priority ranking, folder tree rendering, and secret redaction."""

from __future__ import annotations

import re
from pathlib import PurePosixPath

IGNORED_DIRS = {
    ".git",
    "node_modules",
    ".next",
    "dist",
    "build",
    "out",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "target",
    "vendor",
    ".idea",
    ".vscode",
    "coverage",
}

IGNORED_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Cargo.lock",
    ".DS_Store",
    "Thumbs.db",
}

BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg",
    ".pdf", ".zip", ".tar", ".gz", ".7z", ".rar",
    ".exe", ".dll", ".so", ".dylib", ".bin", ".pyc", ".class",
    ".woff", ".woff2", ".ttf", ".eot", ".mp3", ".mp4", ".wav",
}

HIGH_PRIORITY_FILENAMES = {
    "readme.md",
    "license",
    "license.md",
    "license.txt",
    "package.json",
    "requirements.txt",
    "pyproject.toml",
    "pom.xml",
    "build.gradle",
    "dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    ".env.example",
    ".env.sample",
    "main.py",
    "app.py",
    "server.py",
    "index.ts",
    "index.js",
    "app.ts",
    "app.tsx",
    "main.go",
}

EXTENSION_LANG_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".cpp": "cpp",
    ".c": "c",
    ".go": "go",
    ".rs": "rust",
    ".md": "markdown",
    ".json": "json",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".toml": "toml",
    ".html": "html",
    ".css": "css",
    ".sql": "sql",
    ".sh": "bash",
}

# Patterns tuned to redact common leaked credentials while avoiding false positives on normal code.
_SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"\bghp_[A-Za-z0-9]{30,}\b"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}\b"), "[REDACTED_GITHUB_PAT]"),
    (re.compile(r"\bAIza[0-9A-Za-z\-_]{30,}\b"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----[\s\S]*?-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "[REDACTED_PRIVATE_KEY]"),
    (
        re.compile(
            r"(?im)^([A-Z0-9_]*(?:SECRET|TOKEN|PASSWORD|API_KEY|PRIVATE_KEY)[A-Z0-9_]*\s*=\s*)([^\s#\"']{8,}|\"[^\"]{8,}\"|'[^']{8,}')$"
        ),
        r"\1[REDACTED_ENV_VALUE]",
    ),
]


def is_ignored_path(path: str) -> bool:
    """Return True if a repository path belongs to build junk, lockfiles, or binaries."""
    posix = PurePosixPath(path)
    if any(part in IGNORED_DIRS for part in posix.parts):
        return True
    if posix.name in IGNORED_FILES:
        return True
    if posix.suffix.lower() in BINARY_EXTENSIONS:
        return True
    return False


def detect_language(path: str) -> str:
    """Map a file extension to a syntax-highlighting language label."""
    posix = PurePosixPath(path)
    if posix.name.lower() == "dockerfile":
        return "dockerfile"
    return EXTENSION_LANG_MAP.get(posix.suffix.lower(), "text")


def redact_secrets(text: str) -> tuple[str, int]:
    """Mask potential API keys, tokens, and private keys in file contents."""
    total_redactions = 0
    cleaned = text
    for pattern, replacement in _SECRET_PATTERNS:
        cleaned, count = pattern.subn(replacement, cleaned)
        total_redactions += count
    return cleaned, total_redactions


def rank_file_priority(path: str, size_bytes: int) -> int:
    """Score repository files so config, docs, and entrypoints appear first."""
    posix = PurePosixPath(path)
    name_lower = posix.name.lower()
    score = 0

    if name_lower in HIGH_PRIORITY_FILENAMES:
        score += 100
    if len(posix.parts) == 1:
        score += 30
    elif len(posix.parts) == 2:
        score += 15

    if posix.suffix.lower() in {".py", ".ts", ".tsx", ".js", ".go", ".java", ".rs"}:
        score += 25
    if any(k in name_lower for k in ("route", "api", "model", "schema", "config", "service")):
        score += 20
    if "test" in path.lower():
        score -= 15
    if size_bytes > 50_000:
        score -= 20

    return score


def filter_and_select_paths(
    tree_items: list[dict],
    max_source_files: int = 12,
) -> tuple[list[dict], list[str], list[str], int]:
    """Filter tree blobs and return (kept_blobs, config_paths, source_paths, skipped_count)."""
    kept_blobs: list[dict] = []
    skipped = 0

    for item in tree_items:
        if item.get("type") != "blob":
            continue
        path = item.get("path", "")
        if not path or is_ignored_path(path):
            skipped += 1
            continue
        kept_blobs.append(item)

    manifest_names = {
        "license", "license.md", "license.txt",
        "readme.md", "package.json", "requirements.txt",
        "pyproject.toml", "pom.xml", "dockerfile",
        "docker-compose.yml", "docker-compose.yaml",
        ".env.example", ".env.sample",
    }

    config_paths: list[str] = []
    candidates: list[tuple[int, str]] = []

    for blob in kept_blobs:
        path = blob["path"]
        size = blob.get("size", 0)
        name_lower = PurePosixPath(path).name.lower()
        if name_lower in manifest_names:
            config_paths.append(path)
        else:
            candidates.append((rank_file_priority(path, size), path))

    candidates.sort(key=lambda item: (-item[0], item[1]))
    source_paths = [path for _, path in candidates[:max_source_files]]
    return kept_blobs, config_paths, source_paths, skipped


def build_folder_tree(paths: list[str], max_lines: int = 80) -> str:
    """Render an indented ASCII directory tree from filtered file paths."""
    if not paths:
        return "(empty repository)"

    tree_dict: dict = {}
    for path in sorted(paths):
        node = tree_dict
        for part in path.split("/"):
            node = node.setdefault(part, {})

    lines: list[str] = []

    def _walk(subtree: dict, prefix: str = "") -> None:
        entries = list(subtree.items())
        for idx, (name, children) in enumerate(entries):
            if len(lines) >= max_lines:
                return
            is_last = idx == len(entries) - 1
            connector = "└── " if is_last else "├── "
            suffix = "/" if children else ""
            lines.append(f"{prefix}{connector}{name}{suffix}")
            if children:
                extension = "    " if is_last else "│   "
                _walk(children, prefix + extension)

    _walk(tree_dict)
    if len(lines) >= max_lines:
        lines.append("└── ... (truncated)")
    return "\n".join(lines)
