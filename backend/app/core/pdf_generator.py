"""University- and enterprise-grade PDF blueprint compiler with internal bookmarks, TOC, vector AST diagram, and clickable links."""

from __future__ import annotations

import io
from pathlib import Path, PurePosixPath
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Flowable,
    Image as RLImage,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models import ArchitectureGraph, BlueprintResponse

# Enterprise Brand Color System
MIDNIGHT_NAVY = colors.HexColor("#0A0F1C")
TITANIUM_WHITE = colors.HexColor("#E2E8F0")
OBSIDIAN_SLATE = colors.HexColor("#1E293B")
ELECTRIC_CYAN = colors.HexColor("#0891B2")  # Print-legible cyan-teal on light paper
ROYAL_INDIGO = colors.HexColor("#4F46E5")
SLATE_900 = colors.HexColor("#0F172A")
SLATE_600 = colors.HexColor("#475569")
SLATE_200 = colors.HexColor("#CBD5E1")
SLATE_100 = colors.HexColor("#F1F5F9")
SLATE_50 = colors.HexColor("#F8FAFC")
LINK_BLUE = colors.HexColor("#2563EB")

_EMBLEM_CANDIDATES = [
    Path(__file__).resolve().parents[1] / "assets" / "repoatlas_emblem.jpg",
    Path(r"C:\Users\reham\.gemini\antigravity\brain\2895dee5-f896-472a-a031-42d56f681dd6\repoatlas_emblem_1797702825992.jpg"),
]


class _BookmarkAnchor(Flowable):
    """Zero-height flowable that registers an internal PDF destination and sidebar bookmark."""

    def __init__(self, key: str, title: str | None = None, level: int = 0) -> None:
        super().__init__()
        self.key = key
        self.title = title
        self.level = level
        self.width = 0
        self.height = 0

    def draw(self) -> None:
        self.canv.bookmarkPage(self.key)
        if self.title:
            self.canv.addOutlineEntry(self.title, self.key, level=self.level, closed=False)


def _find_emblem_path() -> Path | None:
    for candidate in _EMBLEM_CANDIDATES:
        if candidate.exists() and candidate.is_file():
            return candidate
    return None


def _license_accent(category: str) -> colors.Color:
    return {
        "permissive": colors.HexColor("#059669"),
        "copyleft": colors.HexColor("#D97706"),
        "unlicensed": colors.HexColor("#DC2626"),
        "custom": ROYAL_INDIGO,
    }.get(category, ROYAL_INDIGO)


def _build_cover_header(repo_full_name: str) -> Table:
    """Build the clean #01040A cover banner with geometric RepoAtlas mark."""
    d = Drawing(24 * mm, 24 * mm)
    d.add(Circle(12 * mm, 12 * mm, 10 * mm, fillColor=MIDNIGHT_NAVY, strokeColor=ELECTRIC_CYAN, strokeWidth=1.4))
    d.add(String(12 * mm, 8.8 * mm, "R", fontName="Helvetica-Bold", fontSize=14, fillColor=TITANIUM_WHITE, textAnchor="middle"))

    title_para = Paragraph(
        "<font size='18' color='#FFFFFF'><b>RepoAtlas</b></font><br/>"
        "<font size='8.5' color='#00D9FF'>AUTOMATED REPOSITORY ARCHITECTURE &amp; STUDY DOSSIER</font><br/>"
        f"<font size='10' color='#CBD5E1'>Repository: <b>{escape(repo_full_name)}</b></font>",
        ParagraphStyle("CoverTitle", fontName="Helvetica", leading=15),
    )

    banner = Table([[d, title_para]], colWidths=[28 * mm, 150 * mm])
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#01040A")),
                ("BOX", (0, 0), (-1, -1), 1.1, colors.HexColor("#0080FF")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return banner


def _build_architecture_drawing(arch: ArchitectureGraph) -> Drawing | None:
    """Draw a vector boxed AST dependency diagram."""
    nodes = arch.nodes[:6]
    if not nodes:
        return None

    width = 178 * mm
    height = 46 * mm
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, rx=3, ry=3, fillColor=SLATE_50, strokeColor=SLATE_200, strokeWidth=0.9))

    cols = min(3, len(nodes))
    box_w = 50 * mm
    box_h = 13 * mm
    x_gap = (width - cols * box_w) / (cols + 1)

    positions: dict[str, tuple[float, float]] = {}
    for idx, node in enumerate(nodes):
        row = idx // 3
        col = idx % 3
        x = x_gap + col * (box_w + x_gap)
        y = height - (17 * mm if row == 0 else 36 * mm)
        positions[node.path] = (x, y)

        is_entry = node.role == "entrypoint"
        fill_col = colors.HexColor("#EEF2FF") if is_entry else colors.white
        border_col = ROYAL_INDIGO if is_entry else SLATE_200
        d.add(Rect(x, y, box_w, box_h, rx=2, ry=2, fillColor=fill_col, strokeColor=border_col, strokeWidth=1.1))
        name = PurePosixPath(node.path).name[:22]
        d.add(String(x + 3 * mm, y + 7.5 * mm, name, fontName="Helvetica-Bold", fontSize=7.5, fillColor=SLATE_900))
        d.add(String(x + 3 * mm, y + 3 * mm, f"role: {node.role}", fontName="Helvetica", fontSize=6.5, fillColor=SLATE_600))

    for edge in arch.edges[:8]:
        if edge.source in positions and edge.target in positions:
            sx, sy = positions[edge.source]
            tx, ty = positions[edge.target]
            x1, y1 = sx + box_w / 2, sy
            x2, y2 = tx + box_w / 2, ty + box_h
            if abs(sy - ty) < 1:
                x1, y1 = sx + box_w, sy + box_h / 2
                x2, y2 = tx, ty + box_h / 2
            d.add(Line(x1, y1, x2, y2, strokeColor=ROYAL_INDIGO, strokeWidth=0.9))
            d.add(Polygon([x2, y2, x2 - 1.4 * mm, y2 + 1.4 * mm, x2 + 1.4 * mm, y2 + 1.4 * mm], fillColor=ROYAL_INDIGO, strokeWidth=0))

    return d


def _draw_page_chrome(canvas, doc) -> None:
    canvas.saveState()
    # Top slim accent rule
    canvas.setStrokeColor(ROYAL_INDIGO)
    canvas.setLineWidth(0.7)
    canvas.line(16 * mm, A4[1] - 11 * mm, A4[0] - 16 * mm, A4[1] - 11 * mm)
    # Bottom footer
    canvas.setStrokeColor(SLATE_200)
    canvas.line(16 * mm, 12 * mm, A4[0] - 16 * mm, 12 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SLATE_600)
    canvas.drawString(16 * mm, 8 * mm, "RepoAtlas • Automated Repository Documentation & Ethical Learning Dossier")
    canvas.drawRightString(A4[0] - 16 * mm, 8 * mm, f"Page {doc.page}")
    canvas.restoreState()


def _section_header(title: str, anchor: str, back_anchor: str = "toc", level: int = 0) -> list:
    """Return a bookmark anchor + a framed section header with a clickable 'Back to Contents' link."""
    header_style = ParagraphStyle("SecHdr", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=SLATE_900)
    back_style = ParagraphStyle("BackLnk", fontName="Helvetica", fontSize=8, leading=12, textColor=LINK_BLUE, alignment=2)
    tbl = Table(
        [[Paragraph(escape(title), header_style), Paragraph(f'<link href="#{back_anchor}"><u>&uarr; Contents</u></link>', back_style)]],
        colWidths=[144 * mm, 34 * mm],
    )
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SLATE_100),
                ("LINEBEFORE", (0, 0), (0, 0), 3.5, ROYAL_INDIGO),
                ("BOX", (0, 0), (-1, -1), 0.7, SLATE_200),
                ("PADDING", (0, 0), (-1, -1), 5.5),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    return [_BookmarkAnchor(anchor, title=title, level=level), tbl, Spacer(1, 3 * mm)]


def render_pdf_bytes(blueprint: BlueprintResponse) -> bytes:
    """Compile a sectioned, clickable, university-grade PDF blueprint."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=15 * mm,
        bottomMargin=17 * mm,
        title=f"RepoAtlas Dossier - {blueprint.repo.full_name}",
        author=blueprint.developer.name,
    )

    styles = getSampleStyleSheet()
    body = ParagraphStyle("BodyClean", parent=styles["Normal"], fontName="Helvetica", fontSize=9, leading=13, textColor=SLATE_900)
    link_style = ParagraphStyle("LinkClean", parent=body, textColor=LINK_BLUE)
    code_style = ParagraphStyle("CodeBlock", fontName="Courier", fontSize=7.2, leading=9.5, textColor=SLATE_900, backColor=SLATE_50)

    r = blueprint.repo
    lic = blueprint.license_audit
    sg = blueprint.setup_guide
    arch = blueprint.architecture
    dev = blueprint.developer
    accent = _license_accent(lic.category)

    story: list = []

    # =========================================================================
    # PAGE 1: EXECUTIVE COVER, CLICKABLE TOC & ARCHITECT SUMMARY
    # =========================================================================
    story.append(_BookmarkAnchor("toc", title="Cover & Table of Contents", level=0))
    story.append(_build_cover_header(r.full_name))
    story.append(Spacer(1, 5 * mm))

    repo_link = f'<link href="{escape(r.html_url)}"><font color="#2563EB"><u>{escape(r.html_url)}</u></font></link>'
    id_rows = [
        [Paragraph(f"<b>Repository:</b> {escape(r.full_name)}", body), Paragraph(f"<b>Branch / Commit:</b> {escape(r.default_branch)} @ {escape(r.commit_sha[:7])}", body)],
        [Paragraph(f"<b>Source URL:</b> {repo_link}", body), Paragraph(f"<b>Language &amp; Metrics:</b> {escape(r.primary_language or 'Mixed')} &bull; {r.stars} stars &bull; {r.forks} forks", body)],
        [Paragraph(f"<b>License Class:</b> {escape(lic.license_name)} ({escape(lic.spdx_id)})", body), Paragraph(f"<b>Files / Redactions:</b> {blueprint.total_files_scanned} scanned &bull; {blueprint.redacted_secrets_total} secrets masked", body)],
    ]
    if r.description:
        id_rows.append([Paragraph(f"<b>Summary:</b> {escape(r.description)}", body), ""])
    id_style = [
        ("BACKGROUND", (0, 0), (-1, -1), SLATE_50),
        ("BOX", (0, 0), (-1, -1), 0.9, SLATE_200),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, SLATE_200),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]
    if r.description:
        id_style.append(("SPAN", (0, 3), (1, 3)))
    id_tbl = Table(id_rows, colWidths=[102 * mm, 76 * mm])
    id_tbl.setStyle(TableStyle(id_style))
    story.append(id_tbl)
    story.append(Spacer(1, 6 * mm))

    dops = blueprint.devops_audit
    toc_rows = [
        [Paragraph("<b>Interactive Section Index (Click any section to jump)</b>", body), Paragraph("<b>Contents</b>", body)],
        [Paragraph('<link href="#sec_license"><font color="#2563EB"><u>1. License &amp; Ethical Use Certificate</u></font></link>', body), Paragraph("SPDX rights, attribution &amp; non-plagiarism terms", body)],
        [Paragraph('<link href="#sec_downloads"><font color="#2563EB"><u>2. Software, Package &amp; Source Downloads</u></font></link>', body), Paragraph("Clickable ZIP archive, runtime installers &amp; packages", body)],
        [Paragraph('<link href="#sec_setup"><font color="#2563EB"><u>3. Prerequisites, Env &amp; Launch Commands</u></font></link>', body), Paragraph("Stack detection, .env variables &amp; setup steps", body)],
        [Paragraph('<link href="#sec_arch"><font color="#2563EB"><u>4. AST Architecture &amp; Dependency Map</u></font></link>', body), Paragraph("Vector dependency diagram, entrypoints &amp; routes", body)],
        [Paragraph('<link href="#sec_devops"><font color="#2563EB"><u>5. DevOps &amp; CI/CD Readiness Scorecard</u></font></link>', body), Paragraph(f"Maturity score: {dops.score}/100 (Grade {escape(dops.grade)})", body)],
        [Paragraph('<link href="#sec_tree"><font color="#2563EB"><u>6. Filtered Repository Structure</u></font></link>', body), Paragraph("Clean directory layout excluding build/binary junk", body)],
        [Paragraph('<link href="#sec_code"><font color="#2563EB"><u>7. Sectioned Code Walkthrough</u></font></link>', body), Paragraph(f"Clickable file index + {len(blueprint.key_files)} annotated code cards", body)],
        [Paragraph('<link href="#sec_dev"><font color="#2563EB"><u>8. About the Architect &amp; Colophon</u></font></link>', body), Paragraph("Profile, technical stack &amp; clickable contact links", body)],
    ]
    toc_tbl = Table(toc_rows, colWidths=[84 * mm, 94 * mm])
    toc_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), SLATE_100),
                ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                ("BOX", (0, 0), (-1, -1), 0.9, ROYAL_INDIGO),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, SLATE_200),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(toc_tbl)
    story.append(Spacer(1, 6 * mm))

    # Prepared By Colophon Box on Cover
    prep_tbl = Table(
        [
            [
                Paragraph(
                    f"<b>Generated By:</b> RepoAtlas Dossier Engine &nbsp;|&nbsp; "
                    f"<b>Architect:</b> {escape(dev.name)} ({escape(dev.degree)}, {escape(dev.university)})",
                    body,
                )
            ]
        ],
        colWidths=[178 * mm],
    )
    prep_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SLATE_50),
                ("BOX", (0, 0), (-1, -1), 0.8, SLATE_200),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(prep_tbl)
    story.append(PageBreak())

    # =========================================================================
    # SECTION 1 & 2: LICENSE & CLICKABLE DOWNLOADS
    # =========================================================================
    story.extend(_section_header("1. License & Ethical Use Certificate", "sec_license"))
    lic_tbl = Table(
        [
            [Paragraph(f"<b>License:</b> {escape(lic.license_name)} ({escape(lic.spdx_id)})", body), Paragraph(f"<b>Category:</b> {escape(lic.category.upper())}", body)],
            [Paragraph(f"<b>Permissions:</b> {escape(', '.join(lic.permissions))}", body), Paragraph(f"<b>Conditions:</b> {escape(', '.join(lic.conditions))}", body)],
            [Paragraph(f"<b>Ethical &amp; Academic Notice:</b> {escape(lic.ethical_notice)}", body), ""],
        ],
        colWidths=[112 * mm, 66 * mm],
    )
    lic_tbl.setStyle(
        TableStyle(
            [
                ("SPAN", (0, 2), (1, 2)),
                ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                ("BOX", (0, 0), (-1, -1), 1.0, accent),
                ("LINEBEFORE", (0, 0), (0, -1), 4.0, accent),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, SLATE_200),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(lic_tbl)
    story.append(Spacer(1, 5 * mm))

    story.extend(_section_header("2. Clickable Software, Package & Repository Downloads", "sec_downloads"))
    if blueprint.download_links:
        dl_rows = [[Paragraph("<b>Category</b>", body), Paragraph("<b>Clickable Official Download / Resource</b>", body)]]
        for dl in blueprint.download_links[:20]:
            dl_rows.append([Paragraph(escape(dl.category), body), Paragraph(f'<link href="{escape(dl.url)}"><u>{escape(dl.label)}</u></link>', link_style)])
    else:
        dl_rows = [[Paragraph("<b>Note</b>", body), Paragraph("Local snapshot analyzed offline.", body)]]
    dl_tbl = Table(dl_rows, colWidths=[46 * mm, 132 * mm])
    dl_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), SLATE_100),
                ("BOX", (0, 0), (-1, -1), 0.9, SLATE_200),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, SLATE_200),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(dl_tbl)
    story.append(PageBreak())

    # =========================================================================
    # SECTION 3, 4 & 5: SETUP, AST ARCHITECTURE & FOLDER TREE
    # =========================================================================
    story.extend(_section_header("3. Prerequisites, Environment & Launch Commands", "sec_setup"))
    setup_tbl = Table(
        [
            [Paragraph("<b>Tech Stack</b>", body), Paragraph(escape(", ".join(sg.detected_stack) or "Not detected"), body)],
            [Paragraph("<b>Prerequisites</b>", body), Paragraph(escape(", ".join(sg.prerequisites)), body)],
            [Paragraph("<b>Env Variables</b>", body), Paragraph(escape(", ".join(sg.env_variables) or "None detected in .env.example"), body)],
            [Paragraph("<b>Run Commands</b>", body), Preformatted("\n".join(sg.run_commands), code_style)],
        ],
        colWidths=[40 * mm, 138 * mm],
    )
    setup_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), SLATE_100),
                ("BOX", (0, 0), (-1, -1), 0.9, SLATE_200),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, SLATE_200),
                ("PADDING", (0, 0), (-1, -1), 5.5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(setup_tbl)
    story.append(Spacer(1, 5 * mm))

    story.extend(_section_header("4. AST Architecture & Dependency Map", "sec_arch"))
    arch_drawing = _build_architecture_drawing(arch)
    if arch_drawing:
        story.append(arch_drawing)
        story.append(Spacer(1, 3 * mm))
    arch_tbl = Table(
        [
            [Paragraph("<b>Entrypoints</b>", body), Paragraph(escape(", ".join(arch.entrypoints) or "None matched"), body)],
            [Paragraph("<b>API Routes</b>", body), Paragraph(escape(", ".join(arch.detected_routes) or "None detected"), body)],
            [
                Paragraph("<b>Module Links</b>", body),
                Paragraph(
                    escape("; ".join(f"{PurePosixPath(e.source).name} -> {PurePosixPath(e.target).name}" for e in arch.edges[:12]))
                    or "No cross-file imports detected among sampled modules",
                    body,
                ),
            ],
        ],
        colWidths=[40 * mm, 138 * mm],
    )
    arch_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), SLATE_100),
                ("BOX", (0, 0), (-1, -1), 0.8, SLATE_200),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, SLATE_200),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(arch_tbl)
    story.append(Spacer(1, 5 * mm))

    story.extend(_section_header(f"5. DevOps & CI/CD Readiness Scorecard ({dops.score}/100 • Grade {dops.grade})", "sec_devops"))
    dops_rows = [
        [Paragraph("<b>Status</b>", body), Paragraph("<b>DevOps Control</b>", body), Paragraph("<b>Details</b>", body)]
    ]
    for chk in dops.checks:
        status_txt = '<font color="#059669"><b>PASS</b></font>' if chk.passed else '<font color="#DC2626"><b>MISS</b></font>'
        dops_rows.append(
            [
                Paragraph(status_txt, body),
                Paragraph(f"{escape(chk.name)} ({chk.weight} pts)", body),
                Paragraph(escape(chk.detail), body),
            ]
        )
    dops_tbl = Table(dops_rows, colWidths=[20 * mm, 76 * mm, 82 * mm])
    dops_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), SLATE_100),
                ("BOX", (0, 0), (-1, -1), 0.9, SLATE_200),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, SLATE_200),
                ("PADDING", (0, 0), (-1, -1), 4.5),
            ]
        )
    )
    story.append(dops_tbl)
    story.append(Spacer(1, 5 * mm))

    story.extend(_section_header("6. Filtered Repository Structure", "sec_tree"))
    tree_tbl = Table([[Preformatted(blueprint.folder_tree, code_style)]], colWidths=[178 * mm])
    tree_tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SLATE_50), ("BOX", (0, 0), (-1, -1), 0.8, SLATE_200), ("PADDING", (0, 0), (-1, -1), 6)]))
    story.append(tree_tbl)
    story.append(PageBreak())

    # =========================================================================
    # SECTION 6: CLICKABLE CODE INDEX + BOXED FILE CARDS
    # =========================================================================
    story.extend(_section_header(f"7. Sectioned Code Walkthrough ({len(blueprint.key_files)} Core Files)", "sec_code"))
    if blueprint.key_files:
        idx_rows = [[Paragraph("<b>File (Click to jump)</b>", body), Paragraph("<b>Lang</b>", body), Paragraph("<b>Size</b>", body), Paragraph("<b>Remote Links</b>", body)]]
        for idx, af in enumerate(blueprint.key_files):
            jump = f'<link href="#file_{idx}"><font color="#2563EB"><u>{escape(af.path)}</u></font></link>'
            ext_links = []
            if af.view_url:
                ext_links.append(f'<link href="{escape(af.view_url)}"><font color="#2563EB"><u>GitHub</u></font></link>')
            if af.raw_url:
                ext_links.append(f'<link href="{escape(af.raw_url)}"><font color="#2563EB"><u>Download</u></font></link>')
            idx_rows.append(
                [
                    Paragraph(jump, body),
                    Paragraph(escape(af.language), body),
                    Paragraph(f"{af.size_bytes} B", body),
                    Paragraph(" | ".join(ext_links) or "Local", body),
                ]
            )
        idx_tbl = Table(idx_rows, colWidths=[92 * mm, 24 * mm, 22 * mm, 40 * mm])
        idx_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), SLATE_100),
                    ("BOX", (0, 0), (-1, -1), 0.9, ROYAL_INDIGO),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, SLATE_200),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(idx_tbl)
        story.append(Spacer(1, 5 * mm))

        for idx, af in enumerate(blueprint.key_files):
            story.append(_BookmarkAnchor(f"file_{idx}", title=af.path, level=1))
            hdr_links = ['<link href="#sec_code"><font color="#2563EB"><u>&uarr; Index</u></font></link>']
            if af.view_url:
                hdr_links.append(f'<link href="{escape(af.view_url)}"><font color="#2563EB"><u>GitHub</u></font></link>')
            if af.raw_url:
                hdr_links.append(f'<link href="{escape(af.raw_url)}"><font color="#2563EB"><u>Download</u></font></link>')

            hdr_para = Paragraph(
                f"<b>{escape(af.path)}</b> &nbsp;"
                f"<font size='8' color='#475569'>({af.size_bytes} B &bull; {escape(af.language)} &bull; {af.redacted_secrets_count} redacted)</font>"
                f" &nbsp;|&nbsp; {' &middot; '.join(hdr_links)}",
                body,
            )
            lines = af.content.splitlines()
            numbered = [f"{i + 1:3d} | {line}" for i, line in enumerate(lines[:85])]
            if len(lines) > 85:
                numbered.append(f"... ({len(lines) - 85} additional lines omitted from PDF; use GitHub/Download link above for full source)")

            file_box = Table([[hdr_para], [Preformatted("\n".join(numbered), code_style)]], colWidths=[178 * mm])
            file_box.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (0, 0), SLATE_100),
                        ("BACKGROUND", (0, 1), (0, 1), SLATE_50),
                        ("BOX", (0, 0), (-1, -1), 0.9, SLATE_200),
                        ("LINEBELOW", (0, 0), (0, 0), 0.6, SLATE_200),
                        ("PADDING", (0, 0), (-1, -1), 5.5),
                    ]
                )
            )
            story.append(file_box)
            story.append(Spacer(1, 4 * mm))

    # =========================================================================
    # SECTION 8: ARCHITECTURAL INSIGHTS & VIVA PREP (IF ENABLED) + ARCHITECT
    # =========================================================================
    story.append(PageBreak())
    if blueprint.ai_insights and blueprint.ai_insights.enabled:
        ai = blueprint.ai_insights
        story.extend(_section_header(f"Architectural Summary & Viva Prep ({ai.provider_used})", "sec_ai"))
        q_html = "<br/>".join(f"<b>{i + 1}.</b> {escape(q)}" for i, q in enumerate(ai.viva_questions))
        ai_tbl = Table(
            [
                [Paragraph(f"<b>Architecture Brief:</b> {escape(ai.architecture_summary)}", body)],
                [Paragraph(f"<b>Viva &amp; Interview Questions:</b><br/>{q_html}", body)],
            ],
            colWidths=[178 * mm],
        )
        ai_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), SLATE_50),
                    ("BOX", (0, 0), (-1, -1), 0.9, ELECTRIC_CYAN),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, SLATE_200),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(ai_tbl)
        story.append(Spacer(1, 5 * mm))

    story.extend(_section_header("8. About the Architect & Project Colophon", "sec_dev"))
    dev_links = []
    if dev.github_url:
        dev_links.append(f'<link href="{escape(dev.github_url)}"><font color="#2563EB"><u>GitHub: {escape(dev.github_url)}</u></font></link>')
    if dev.linkedin_url:
        dev_links.append(f'<link href="{escape(dev.linkedin_url)}"><font color="#2563EB"><u>LinkedIn: {escape(dev.linkedin_url)}</u></font></link>')
    if dev.email:
        dev_links.append(f'<link href="mailto:{escape(dev.email)}"><font color="#2563EB"><u>Email: {escape(dev.email)}</u></font></link>')

    dev_tbl = Table(
        [
            [Paragraph(f"<b>Name &amp; Role:</b> {escape(dev.name)} &mdash; {escape(dev.role)}", body)],
            [Paragraph(f"<b>Institution:</b> {escape(dev.university)} ({escape(dev.degree)})", body)],
            [Paragraph(f"<b>Summary:</b> {escape(dev.bio)}", body)],
            [Paragraph(f"<b>Core Technical Stack:</b> {escape(', '.join(dev.skills))}", body)],
            [Paragraph(f"<b>Connect:</b> {' &nbsp;|&nbsp; '.join(dev_links) or 'Configure links in developer_profile.json'}", body)],
        ],
        colWidths=[178 * mm],
    )
    dev_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SLATE_50),
                ("BOX", (0, 0), (-1, -1), 1.0, ROYAL_INDIGO),
                ("LINEBEFORE", (0, 0), (0, -1), 4.0, ROYAL_INDIGO),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, SLATE_200),
                ("PADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(dev_tbl)

    doc.build(story, onFirstPage=_draw_page_chrome, onLaterPages=_draw_page_chrome)
    return buffer.getvalue()
