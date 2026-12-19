"""Assembles Markdown and sectioned, interactive HTML study blueprints."""

from __future__ import annotations

import html
import json

from app.models import (
    AIInsights,
    AnnotatedFile,
    ArchitectureGraph,
    BlueprintResponse,
    DeveloperProfile,
    DevOpsAudit,
    DownloadLink,
    LicenseAudit,
    RepoSummary,
    SetupGuide,
)

ATLAS_TITAN_SVG = """<svg width="34" height="34" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="RepoAtlas Mark">
  <circle cx="16" cy="16" r="14" stroke="#00d9ff" stroke-width="1.8"/>
  <path d="M11 21V11h6c2.2 0 3.5 1.1 3.5 3s-1.3 2.8-3.2 3l3.7 4h-2.8l-3.3-3.8H13.3V21H11zm2.3-5.6h3.4c1.2 0 1.8-.5 1.8-1.4s-.6-1.4-1.8-1.4h-3.4v2.8z" fill="currentColor"/>
</svg>"""


def render_markdown_report(
    repo: RepoSummary,
    license_audit: LicenseAudit,
    setup_guide: SetupGuide,
    architecture: ArchitectureGraph,
    devops_audit: DevOpsAudit,
    download_links: list[DownloadLink],
    folder_tree: str,
    key_files: list[AnnotatedFile],
    redacted_secrets_total: int,
    developer: DeveloperProfile,
    ai_insights: AIInsights | None = None,
) -> str:
    """Render a structured Markdown study blueprint with section links."""
    lines: list[str] = [
        f"# RepoAtlas Study Blueprint: `{repo.full_name}`",
        "",
        f"> **Source:** {repo.html_url}  ",
        f"> **Branch / Commit:** `{repo.default_branch}` @ `{repo.commit_sha[:7]}`  ",
        f"> **Language:** {repo.primary_language or 'Mixed'} | **Stars:** {repo.stars} | **Forks:** {repo.forks} | **DevOps Score:** {devops_audit.score}/100 (Grade {devops_audit.grade})",
        "",
        "## Table of Contents",
        "1. [License & Ethical Use Certificate](#1-license--ethical-use-certificate)",
        "2. [Software Prerequisites & Download Links](#2-software-prerequisites--download-links)",
        "3. [AST Architecture & Dependency Graph](#3-ast-architecture--dependency-graph)",
        "4. [DevOps & CI/CD Readiness Scorecard](#4-devops--cicd-readiness-scorecard)",
        "5. [Filtered Folder Structure](#5-filtered-folder-structure)",
        "6. [High-Signal Code Walkthrough](#6-high-signal-code-walkthrough)",
        "7. [About the Architect](#7-about-the-architect)",
        "",
    ]

    if repo.description:
        lines.extend([f"**Repository Description:** {repo.description}", ""])

    lines.extend(
        [
            "---",
            "",
            "## 1. License & Ethical Use Certificate",
            "",
            f"- **Detected License:** {license_audit.license_name} (`{license_audit.spdx_id}`)",
            f"- **Category:** `{license_audit.category}`",
            f"- **Permissions:** {', '.join(license_audit.permissions)}",
            f"- **Conditions:** {', '.join(license_audit.conditions)}",
            f"- **Limitations:** {', '.join(license_audit.limitations)}",
            "",
            f"> **Ethical & Academic Integrity Notice:** {license_audit.ethical_notice}",
            "",
            "---",
            "",
            "## 2. Software Prerequisites & Download Links",
            "",
            f"- **Detected Tech Stack:** {', '.join(setup_guide.detected_stack) or 'Not detected'}",
            f"- **Prerequisites:** {', '.join(setup_guide.prerequisites)}",
            f"- **Environment Variables:** {', '.join(f'`{k}`' for k in setup_guide.env_variables) or 'None detected'}",
            f"- **Secrets Redacted:** {redacted_secrets_total}",
            "",
        ]
    )

    if download_links:
        lines.append("### Clickable Downloads & Official Software Links")
        for dl in download_links:
            lines.append(f"- **[{dl.category}]** [{dl.label}]({dl.url})")
        lines.append("")

    lines.extend(["### Run Commands", "```bash", *setup_guide.run_commands, "```", ""])

    if setup_guide.dependencies:
        lines.append("### Detected Packages")
        for manifest, pkgs in setup_guide.dependencies.items():
            lines.append(f"- **{manifest}:** {', '.join(f'`{p}`' for p in pkgs)}")
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## 3. AST Architecture & Dependency Graph",
            "",
            f"- **Entrypoints:** {', '.join(f'`{e}`' for e in architecture.entrypoints) or 'Not automatically matched'}",
            f"- **Detected API Routes:** {', '.join(f'`{r}`' for r in architecture.detected_routes) or 'None detected'}",
            "",
            "```mermaid",
            architecture.mermaid_diagram,
            "```",
            "",
            "---",
            "",
            "## 4. DevOps & CI/CD Readiness Scorecard",
            "",
            f"- **Maturity Score:** {devops_audit.score}/100 (Grade `{devops_audit.grade}`)",
            f"- **Detected DevOps Tools:** {', '.join(devops_audit.detected_tools) or 'None detected'}",
            "",
            *[f"- [{'x' if c.passed else ' '}] **{c.name}** ({c.weight} pts) — {c.detail}" for c in devops_audit.checks],
            "",
            "---",
            "",
            "## 5. Filtered Folder Structure",
            "",
            "```text",
            folder_tree,
            "```",
            "",
        ]
    )

    if key_files:
        lines.extend(["---", "", "## 6. High-Signal Code Walkthrough", ""])
        for af in key_files:
            link_note = f" | [View on GitHub]({af.view_url})" if af.view_url else ""
            raw_note = f" | [Download Raw]({af.raw_url})" if af.raw_url else ""
            lines.extend(
                [
                    f"### `{af.path}` ({af.size_bytes} bytes, redactions: {af.redacted_secrets_count}){link_note}{raw_note}",
                    f"```{af.language}",
                    af.content.rstrip(),
                    "```",
                    "",
                ]
            )

    if ai_insights and ai_insights.enabled:
        lines.extend(
            [
                "---",
                "",
                f"## Architectural Insights & Viva Prep (`{ai_insights.provider_used}`)",
                "",
                ai_insights.architecture_summary,
                "",
                "### Likely Interview / Viva Questions",
                *[f"{idx + 1}. {q}" for idx, q in enumerate(ai_insights.viva_questions)],
                "",
            ]
        )

    lines.extend(
        [
            "---",
            "",
            "## 7. About the Architect",
            "",
            f"- **Architect:** {developer.name} — {developer.role}",
            f"- **Academic Profile:** {developer.degree}, {developer.university}",
            f"- **Bio:** {developer.bio}",
            f"- **Core Stack:** {', '.join(developer.skills)}",
        ]
    )
    return "\n".join(lines)


def render_html_report(blueprint: BlueprintResponse) -> str:
    """Render a sectioned, multi-theme standalone HTML dossier with an interactive Code Explorer."""
    r = blueprint.repo
    lic = blueprint.license_audit
    sg = blueprint.setup_guide
    arch = blueprint.architecture
    dev = blueprint.developer
    dops = blueprint.devops_audit

    dops_rows = "".join(
        f'<tr><td>{"PASS" if c.passed else "MISSING"}</td><td><strong>{html.escape(c.name)}</strong></td><td>{html.escape(c.detail)} ({c.weight} pts)</td></tr>'
        for c in dops.checks
    )
    dops_recs = "".join(f"<li>{html.escape(rec)}</li>" for rec in dops.recommendations)
    ai = blueprint.ai_insights
    ai_html = ""
    if ai and ai.enabled:
        q_items = "".join(f"<li>{html.escape(q)}</li>" for q in ai.viva_questions)
        ai_html = (
            f'<div class="card" style="margin-top:16px;"><h2>Architectural Summary &amp; Viva Prep ({html.escape(ai.provider_used)})</h2>'
            f"<p>{html.escape(ai.architecture_summary)}</p>"
            f"<ol>{q_items}</ol></div>"
        )

    files_json = json.dumps(
        [
            {
                "path": af.path,
                "size": af.size_bytes,
                "lang": af.language,
                "redacted": af.redacted_secrets_count,
                "view_url": af.view_url,
                "raw_url": af.raw_url,
                "content": af.content,
            }
            for af in blueprint.key_files
        ]
    ).replace("</", "<\\/")

    links_rows = "".join(
        f'<tr><td class="cat">{html.escape(dl.category)}</td>'
        f'<td><a href="{html.escape(dl.url)}" target="_blank" rel="noopener">{html.escape(dl.label)}</a></td></tr>'
        for dl in blueprint.download_links
    ) or '<tr><td colspan="2">No remote download links for local snapshot.</td></tr>'

    deps_items = "".join(
        f"<li><strong>{html.escape(k)}:</strong> {html.escape(', '.join(v))}</li>"
        for k, v in sg.dependencies.items()
    ) or "<li>No package manifests detected.</li>"

    edges_items = "".join(
        f"<li><code>{html.escape(e.source)}</code> &rarr; <code>{html.escape(e.target)}</code></li>"
        for e in arch.edges[:25]
    ) or "<li>No cross-file imports detected among sampled modules.</li>"

    skills_chips = "".join(f'<span class="chip">{html.escape(s)}</span>' for s in dev.skills)
    dev_links = []
    if dev.github_url:
        dev_links.append(f'<a href="{html.escape(dev.github_url)}" target="_blank" rel="noopener">GitHub</a>')
    if dev.linkedin_url:
        dev_links.append(f'<a href="{html.escape(dev.linkedin_url)}" target="_blank" rel="noopener">LinkedIn</a>')
    if dev.email:
        dev_links.append(f'<a href="mailto:{html.escape(dev.email)}">{html.escape(dev.email)}</a>')
    dev_links_html = " &middot; ".join(dev_links)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>RepoAtlas Blueprint — {html.escape(r.full_name)}</title>
  <style>
    :root {{
      --bg: #0c1017; --surface: #121821; --surface2: #18202c; --border: #273244;
      --text: #e6edf3; --muted: #8b949e; --accent: #5b78a8; --link: #7da6db;
    }}
    body[data-theme="light"] {{
      --bg: #f5f7fa; --surface: #ffffff; --surface2: #f0f3f7; --border: #d0d7de;
      --text: #161b22; --muted: #57606a; --accent: #365985; --link: #294e7a;
    }}
    body[data-theme="midnight"] {{
      --bg: #090d16; --surface: #0f1624; --surface2: #152033; --border: #24334d;
      --text: #e4ecf7; --muted: #8ea1bf; --accent: #5cc8d7; --link: #77d4e1;
    }}
    body[data-theme="paper"] {{
      --bg: #f4f1ea; --surface: #fcfaf5; --surface2: #ede8dc; --border: #d5cdbd;
      --text: #1f1d18; --muted: #625c50; --accent: #4c6278; --link: #38516b;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: var(--bg); color: var(--text); line-height: 1.55; }}
    .shell {{ display: grid; grid-template-columns: 255px 1fr; min-height: 100vh; }}
    @media (max-width: 860px) {{ .shell {{ grid-template-columns: 1fr; }} aside.rail {{ position: static !important; height: auto !important; }} }}
    aside.rail {{
      position: sticky; top: 0; height: 100vh; overflow-y: auto;
      background: var(--surface); border-right: 1px solid var(--border); padding: 18px 14px;
      display: flex; flex-direction: column; justify-content: space-between; gap: 16px;
    }}
    .brand {{ display: flex; align-items: center; gap: 10px; padding-bottom: 12px; border-bottom: 1px solid var(--border); }}
    .brand svg {{ width: 38px; height: 38px; flex-shrink: 0; }}
    .brand-title {{ font-weight: 800; font-size: 1.05rem; letter-spacing: -0.02em; }}
    .brand-sub {{ font-size: 0.72rem; color: var(--muted); }}
    .nav-btn {{
      width: 100%; text-align: left; background: transparent; color: var(--muted);
      border: 1px solid transparent; padding: 9px 11px; border-radius: 7px; font-weight: 600;
      font-size: 0.86rem; cursor: pointer; margin-bottom: 4px;
    }}
    .nav-btn:hover {{ background: var(--surface2); color: var(--text); }}
    .nav-btn.active {{ background: var(--surface2); color: var(--text); border-color: var(--accent); }}
    .theme-row {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px; }}
    .theme-pill {{
      background: var(--surface2); color: var(--muted); border: 1px solid var(--border);
      padding: 5px 8px; border-radius: 6px; font-size: 0.75rem; font-weight: 600; cursor: pointer;
    }}
    .theme-pill.active {{ border-color: var(--accent); color: var(--text); }}
    main.content {{ padding: 26px 28px 60px; max-width: 1040px; width: 100%; }}
    .topbar {{ display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px; margin-bottom: 20px; border-bottom: 1px solid var(--border); padding-bottom: 14px; }}
    .btn {{ background: var(--accent); color: #fff; border: 0; padding: 8px 14px; border-radius: 7px; font-weight: 600; cursor: pointer; font-size: 0.84rem; }}
    .sec {{ display: none; }}
    .sec.active {{ display: block; }}
    .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 18px 20px; margin-bottom: 16px; }}
    .card h2 {{ margin: 0 0 10px; font-size: 1.12rem; border-bottom: 1px solid var(--border); padding-bottom: 8px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
    td {{ padding: 8px 6px; border-bottom: 1px solid var(--border); }}
    td.cat {{ width: 165px; color: var(--muted); font-size: 0.76rem; font-weight: 700; text-transform: uppercase; }}
    a {{ color: var(--link); text-decoration: none; font-weight: 600; }}
    a:hover {{ text-decoration: underline; }}
    pre {{ background: #0b0f16; color: #dbe5f1; padding: 14px; border-radius: 8px; overflow-x: auto; font-size: 0.82rem; border: 1px solid var(--border); margin: 0; }}
    .code-split {{ display: grid; grid-template-columns: 240px 1fr; gap: 14px; align-items: start; }}
    @media (max-width: 760px) {{ .code-split {{ grid-template-columns: 1fr; }} }}
    .file-list {{ background: var(--surface2); border: 1px solid var(--border); border-radius: 8px; padding: 6px; max-height: 520px; overflow-y: auto; }}
    .file-tab {{ width: 100%; text-align: left; background: transparent; border: 0; color: var(--muted); padding: 7px 9px; border-radius: 6px; cursor: pointer; font-family: monospace; font-size: 0.78rem; display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    .file-tab:hover {{ color: var(--text); background: var(--surface); }}
    .file-tab.active {{ background: var(--surface); color: var(--text); border: 1px solid var(--accent); }}
    .chip {{ display: inline-block; padding: 3px 9px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface2); font-size: 0.76rem; margin: 3px 4px 0 0; }}
    @media print {{
      aside.rail, .no-print {{ display: none !important; }}
      .shell {{ display: block; }}
      .sec {{ display: block !important; break-inside: avoid; }}
    }}
  </style>
</head>
<body data-theme="obsidian">
  <div class="shell">
    <aside class="rail">
      <div>
        <div class="brand">
          {ATLAS_TITAN_SVG}
          <div>
            <div class="brand-title">RepoAtlas</div>
            <div class="brand-sub">Sectioned Study Dossier</div>
          </div>
        </div>
        <div style="margin-top:12px;">
          <button class="nav-btn active" data-sec="overview">1. Overview &amp; License</button>
          <button class="nav-btn" data-sec="downloads">2. Software &amp; Downloads</button>
          <button class="nav-btn" data-sec="setup">3. Setup &amp; Prerequisites</button>
          <button class="nav-btn" data-sec="arch">4. AST Architecture</button>
          <button class="nav-btn" data-sec="devops">5. DevOps Readiness ({dops.score}/100)</button>
          <button class="nav-btn" data-sec="tree">6. Folder Structure</button>
          <button class="nav-btn" data-sec="code">7. Code Explorer ({len(blueprint.key_files)})</button>
          <button class="nav-btn" data-sec="dev">8. About Architect</button>
        </div>
      </div>
      <div>
        <div style="font-size:0.72rem; color:var(--muted); margin-bottom:6px; font-weight:700; text-transform:uppercase;">Theme</div>
        <div class="theme-row">
          <button class="theme-pill active" data-t="obsidian">Obsidian</button>
          <button class="theme-pill" data-t="light">Light</button>
          <button class="theme-pill" data-t="midnight">Midnight</button>
          <button class="theme-pill" data-t="paper">Paper</button>
        </div>
      </div>
    </aside>

    <main class="content">
      <div class="topbar">
        <div>
          <h1 style="margin:0; font-size:1.45rem;">{html.escape(r.full_name)}</h1>
          <div style="color:var(--muted); font-size:0.88rem;">
            <a href="{html.escape(r.html_url)}" target="_blank" rel="noopener">{html.escape(r.html_url)}</a>
            &bull; Branch <code>{html.escape(r.default_branch)}</code> @ <code>{html.escape(r.commit_sha[:7])}</code> &bull; ★ {r.stars}
          </div>
        </div>
        <button class="btn no-print" onclick="window.print()">Print / Save PDF</button>
      </div>

      <section class="sec active" id="sec-overview">
        <div class="card">
          <h2>License &amp; Ethical Use Certificate ({html.escape(lic.spdx_id)} &bull; {html.escape(lic.category.upper())})</h2>
          <p><strong>License:</strong> {html.escape(lic.license_name)}</p>
          <p><strong>Permissions:</strong> {html.escape(', '.join(lic.permissions))}</p>
          <p><strong>Conditions:</strong> {html.escape(', '.join(lic.conditions))}</p>
          <p style="margin-bottom:0;"><strong>Academic &amp; Ethical Notice:</strong> {html.escape(lic.ethical_notice)}</p>
        </div>
      </section>

      <section class="sec" id="sec-downloads">
        <div class="card">
          <h2>Clickable Software, Package &amp; Repository Downloads</h2>
          <table>{links_rows}</table>
        </div>
      </section>

      <section class="sec" id="sec-setup">
        <div class="card">
          <h2>Prerequisites &amp; Launch Guide</h2>
          <p><strong>Detected Stack:</strong> {html.escape(', '.join(sg.detected_stack) or 'Not detected')}</p>
          <p><strong>Prerequisites:</strong> {html.escape(', '.join(sg.prerequisites))}</p>
          <p><strong>Env Variables:</strong> {html.escape(', '.join(sg.env_variables) or 'None detected')}</p>
          <ul>{deps_items}</ul>
          <pre><code>{html.escape(chr(10).join(sg.run_commands))}</code></pre>
        </div>
      </section>

      <section class="sec" id="sec-arch">
        <div class="card">
          <h2>AST Architecture &amp; Dependency Links</h2>
          <p><strong>Entrypoints:</strong> {html.escape(', '.join(arch.entrypoints) or 'None matched')}</p>
          <p><strong>Detected Routes:</strong> {html.escape(', '.join(arch.detected_routes) or 'None detected')}</p>
          <ul>{edges_items}</ul>
          <pre><code>{html.escape(arch.mermaid_diagram)}</code></pre>
        </div>
        {ai_html}
      </section>

      <section class="sec" id="sec-devops">
        <div class="card">
          <h2>DevOps &amp; CI/CD Readiness Scorecard ({dops.score}/100 &bull; Grade {html.escape(dops.grade)})</h2>
          <p><strong>Detected Tools:</strong> {html.escape(', '.join(dops.detected_tools) or 'None detected')}</p>
          <table>{dops_rows}</table>
          <h3 style="margin:14px 0 6px; font-size:0.95rem;">Recommendations</h3>
          <ul>{dops_recs}</ul>
        </div>
      </section>

      <section class="sec" id="sec-tree">
        <div class="card">
          <h2>Filtered Repository Tree ({blueprint.total_files_scanned} scanned, {blueprint.skipped_files_count} skipped)</h2>
          <pre><code>{html.escape(blueprint.folder_tree)}</code></pre>
        </div>
      </section>

      <section class="sec" id="sec-code">
        <div class="card">
          <h2>Interactive Code Explorer</h2>
          <div class="code-split">
            <div class="file-list" id="fileList"></div>
            <div>
              <div id="codeMeta" style="font-size:0.84rem; color:var(--muted); margin-bottom:8px;"></div>
              <pre><code id="codeView">Select a file from the left panel to inspect it cleanly without scrolling.</code></pre>
            </div>
          </div>
        </div>
      </section>

      <section class="sec" id="sec-dev">
        <div class="card">
          <h2>About the Architect</h2>
          <p style="margin:0 0 4px;"><strong>{html.escape(dev.name)}</strong> &mdash; {html.escape(dev.role)}</p>
          <p style="margin:0 0 10px; color:var(--muted);">{html.escape(dev.degree)} &bull; {html.escape(dev.university)}</p>
          <p style="margin:0 0 10px;">{html.escape(dev.bio)}</p>
          <div>{skills_chips}</div>
          <p style="margin:12px 0 0;">{dev_links_html}</p>
        </div>
      </section>
    </main>
  </div>

  <script>
    const FILES = {files_json};
    document.querySelectorAll(".nav-btn").forEach(btn => {{
      btn.addEventListener("click", () => {{
        document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        document.querySelectorAll(".sec").forEach(s => s.classList.remove("active"));
        document.getElementById("sec-" + btn.dataset.sec).classList.add("active");
      }});
    }});
    document.querySelectorAll(".theme-pill").forEach(p => {{
      p.addEventListener("click", () => {{
        document.querySelectorAll(".theme-pill").forEach(x => x.classList.remove("active"));
        p.classList.add("active");
        document.body.dataset.theme = p.dataset.t;
      }});
    }});
    const fileList = document.getElementById("fileList");
    const codeMeta = document.getElementById("codeMeta");
    const codeView = document.getElementById("codeView");
    function selectFile(idx) {{
      const f = FILES[idx];
      if (!f) return;
      document.querySelectorAll(".file-tab").forEach((el, i) => el.classList.toggle("active", i === idx));
      let links = "";
      if (f.view_url) links += ` &bull; <a href="${{f.view_url}}" target="_blank" rel="noopener">View on GitHub</a>`;
      if (f.raw_url) links += ` &bull; <a href="${{f.raw_url}}" target="_blank" rel="noopener">Download File</a>`;
      codeMeta.innerHTML = `<strong>${{f.path}}</strong> (${{f.size}} B &bull; ${{f.lang}} &bull; ${{f.redacted}} redacted)${{links}}`;
      codeView.textContent = f.content;
    }}
    FILES.forEach((f, idx) => {{
      const b = document.createElement("button");
      b.className = "file-tab" + (idx === 0 ? " active" : "");
      b.textContent = f.path;
      b.addEventListener("click", () => selectFile(idx));
      fileList.appendChild(b);
    }});
    if (FILES.length) selectFile(0);
  </script>
</body>
</html>"""
