"""Command-line runner for RepoAtlas (supports both local folders and GitHub URLs)."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from app.core.analyzer import analyze_github_repo, analyze_local_repo
from app.core.pdf_generator import render_pdf_bytes


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a RepoAtlas study blueprint.")
    parser.add_argument("target", help="Public GitHub URL or local folder path")
    parser.add_argument(
        "--format",
        choices=["pdf", "md", "html"],
        default="pdf",
        help="Output format (default: pdf)",
    )
    parser.add_argument("--out", default=None, help="Output file path")
    parser.add_argument("--max-files", type=int, default=12, help="Max source files to include")
    args = parser.parse_args()

    target_path = Path(args.target)
    if target_path.exists() and target_path.is_dir():
        blueprint = analyze_local_repo(str(target_path), max_files=args.max_files)
    else:
        blueprint = asyncio.run(analyze_github_repo(args.target, max_files=args.max_files))

    ext = "md" if args.format == "md" else args.format
    out_path = Path(args.out or f"{blueprint.repo.name}_blueprint.{ext}")

    if args.format == "pdf":
        out_path.write_bytes(render_pdf_bytes(blueprint))
    elif args.format == "md":
        out_path.write_text(blueprint.markdown_report, encoding="utf-8")
    else:
        out_path.write_text(blueprint.html_report or "", encoding="utf-8")

    print(f"Generated {args.format.upper()} blueprint -> {out_path.resolve()}")


if __name__ == "__main__":
    main()
