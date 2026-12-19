"""Deterministic AST and import-graph analyzer (Python stdlib ast + JS/TS/Java/C++ patterns)."""

from __future__ import annotations

import ast
import re
from pathlib import PurePosixPath

from app.models import ArchitectureGraph, ModuleEdge, ModuleNode

_JS_IMPORT_RE = re.compile(
    r"""(?:import\s+(?:[\s\S]*?from\s+)?['"]([^'"]+)['"]|require\(\s*['"]([^'"]+)['"]\s*\))"""
)
_JS_FUNC_RE = re.compile(r"(?:export\s+)?(?:async\s+)?function\s+([A-Za-z0-9_]+)\s*\(")
_ROUTE_RE = re.compile(r"""@(?:app|router|bp)\.(get|post|put|delete|patch)\(\s*['"]([^'"]+)['"]""", re.I)


def _analyze_python_source(path: str, content: str) -> tuple[list[str], list[str], list[str]]:
    """Return (raw_imports, symbols, routes) using Python's built-in AST."""
    imports: list[str] = []
    symbols: list[str] = []
    routes: list[str] = []

    try:
        tree = ast.parse(content)
    except SyntaxError:
        return imports, symbols, routes

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if not node.name.startswith("_"):
                symbols.append(node.name)

    for method, route_path in _ROUTE_RE.findall(content):
        routes.append(f"{method.upper()} {route_path}")

    return imports, symbols[:8], routes[:8]


def _analyze_js_ts_source(content: str) -> tuple[list[str], list[str], list[str]]:
    """Extract imports, exported functions, and basic Express/Fastify routes from JS/TS."""
    imports = [m[0] or m[1] for m in _JS_IMPORT_RE.findall(content) if (m[0] or m[1])]
    symbols = _JS_FUNC_RE.findall(content)[:8]
    routes = [f"{m[0].upper()} {m[1]}" for m in _ROUTE_RE.findall(content)][:8]
    return imports, symbols, routes


def _resolve_internal_target(source_path: str, raw_import: str, all_paths: set[str], module_index: dict[str, str]) -> str | None:
    """Resolve an import string to an internal repository file path if it matches one."""
    # Python dotted module (e.g. app.core.analyzer -> backend/app/core/analyzer.py)
    dotted = raw_import.replace(".", "/")
    for suffix in (".py", "/__init__.py"):
        candidate = f"{dotted}{suffix}"
        if candidate in module_index:
            return module_index[candidate]

    # Relative JS/TS import (e.g. ./utils/foo or ../models)
    if raw_import.startswith("."):
        base_dir = PurePosixPath(source_path).parent
        joined = PurePosixPath(base_dir / raw_import).as_posix()
        # Normalize .. segments manually
        parts: list[str] = []
        for part in joined.split("/"):
            if part in ("", "."):
                continue
            if part == "..":
                if parts:
                    parts.pop()
            else:
                parts.append(part)
        norm = "/".join(parts)
        for ext in ("", ".ts", ".tsx", ".js", ".jsx", "/index.ts", "/index.js"):
            if f"{norm}{ext}" in all_paths:
                return f"{norm}{ext}"
    return None


def _classify_role(path: str, routes: list[str]) -> str:
    name = PurePosixPath(path).name.lower()
    if name in {"main.py", "app.py", "server.py", "index.ts", "index.js", "cli.py", "web_server.py"}:
        return "entrypoint"
    if routes or any(k in path.lower() for k in ("api/", "routes", "controller")):
        return "api"
    if any(k in name for k in ("model", "schema", "db", "entity")):
        return "model"
    if "test" in path.lower():
        return "test"
    return "module"


def build_architecture_graph(files_content: dict[str, str]) -> ArchitectureGraph:
    """Build a deterministic module dependency graph and Mermaid flowchart."""
    all_paths = set(files_content.keys())
    module_index: dict[str, str] = {}
    for p in all_paths:
        module_index[p] = p
        # Index suffix variants (e.g. backend/app/models.py -> app/models.py)
        parts = p.split("/")
        for i in range(1, len(parts)):
            suffix = "/".join(parts[i:])
            module_index.setdefault(suffix, p)

    nodes: list[ModuleNode] = []
    edges: list[ModuleEdge] = []
    edge_seen: set[tuple[str, str]] = set()
    all_routes: list[str] = []

    for path in sorted(files_content.keys()):
        ext = PurePosixPath(path).suffix.lower()
        content = files_content[path]
        if ext == ".py":
            imports, symbols, routes = _analyze_python_source(path, content)
        elif ext in {".js", ".jsx", ".ts", ".tsx"}:
            imports, symbols, routes = _analyze_js_ts_source(content)
        else:
            continue

        all_routes.extend(f"{r} ({PurePosixPath(path).name})" for r in routes)
        nodes.append(
            ModuleNode(
                path=path,
                role=_classify_role(path, routes),
                symbols=symbols,
                routes=routes,
            )
        )

        for imp in imports:
            target = _resolve_internal_target(path, imp, all_paths, module_index)
            if target and target != path and (path, target) not in edge_seen:
                edge_seen.add((path, target))
                edges.append(ModuleEdge(source=path, target=target))

    # Build Mermaid diagram using compact safe node IDs.
    id_map = {node.path: f"N{idx}" for idx, node in enumerate(nodes[:24])}
    mermaid_lines = ["flowchart LR"]
    for node in nodes[:24]:
        nid = id_map[node.path]
        label = PurePosixPath(node.path).name
        mermaid_lines.append(f'    {nid}["{label} ({node.role})"]')
    for edge in edges[:36]:
        if edge.source in id_map and edge.target in id_map:
            mermaid_lines.append(f"    {id_map[edge.source]} --> {id_map[edge.target]}")

    entrypoints = [n.path for n in nodes if n.role == "entrypoint"]
    return ArchitectureGraph(
        nodes=nodes[:30],
        edges=edges[:50],
        entrypoints=entrypoints,
        detected_routes=list(dict.fromkeys(all_routes))[:20],
        mermaid_diagram="\n".join(mermaid_lines),
    )
