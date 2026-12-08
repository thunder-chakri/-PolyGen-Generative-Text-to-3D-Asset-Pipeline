"""Generate formatted PDF Project Report and PPTX Presentation from evaluation results."""

from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.config import DOCS_DIR, EVALUATION_DIR


def load_evaluation() -> dict:
    eval_path = EVALUATION_DIR / "evaluation_results.json"
    return json.loads(eval_path.read_text(encoding="utf-8"))


def build_pdf_report(eval_data: dict, out_path: Path) -> None:
    """Create a multi-page formatted PDF Project Report with tables and benchmark charts."""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        rightMargin=50,
        leftMargin=50,
        topMargin=50,
        bottomMargin=50,
        title="PolyGen: Generative Text-to-3D Asset Pipeline - Project Report",
        author="G Jnana Chaitanya Reddy",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "PolyTitle",
        parent=styles["Title"],
        fontSize=22,
        leading=26,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=10,
    )
    h1_style = ParagraphStyle(
        "PolyH1",
        parent=styles["Heading1"],
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#0369A1"),
        spaceBefore=14,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "PolyBody",
        parent=styles["BodyText"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=6,
    )

    s = eval_data["summary"]
    story = [
        Paragraph('"PolyGen": Generative Text-to-3D Asset Pipeline', title_style),
        Paragraph(
            "<b>Internship Project Report</b> &nbsp;|&nbsp; Infotact Solutions (Generative AI Domain)<br/>"
            "<b>Assignment Ref.:</b> ITS/GAI/1318 &nbsp;|&nbsp; <b>Intern:</b> G Jnana Chaitanya Reddy &nbsp;|&nbsp; "
            "<b>Team:</b> Group No 14",
            body_style,
        ),
        Spacer(1, 12),
        Paragraph("1. Executive Summary & Problem Statement", h1_style),
        Paragraph(
            "Manual 3D asset creation for video games, virtual reality (VR), and spatial computing pipelines requires "
            "intensive sculpting, UV unwrapping, and Physically Based Rendering (PBR) texture painting in tools such as "
            "Blender or Maya. PolyGen automates this workflow through a six-stage generative pipeline that converts natural "
            "language descriptions into game-ready, UV-unwrapped, PBR-textured binary glTF 2.0 (.glb), .gltf, and .obj assets.",
            body_style,
        ),
        Paragraph("2. Six-Stage Generative Architecture", h1_style),
        Paragraph(
            "<b>Stage 1 — Prompt Engineering & Semantic Blueprint:</b> TF-IDF + cosine similarity retrieval maps free-form prompts "
            "into structural sub-meshes, emissive accents, and target PBR surface properties.<br/>"
            "<b>Stage 2 — 3D Geometry Synthesis:</b> Multi-part semantic 3D composer (with TripoSR/Shap-E adapter hooks) constructs "
            "recognizable, manifold multi-component meshes (e.g., broadsword blade, fuller, crossguard, grip, pommel, sapphire gem).<br/>"
            "<b>Stage 3 — Automatic UV Unwrapping:</b> Seam-split triplanar box projection packs every sub-mesh into padded material atlas tiles.<br/>"
            "<b>Stage 4 — PBR Texture & ControlNet Depth Synthesis:</b> Generates aligned Albedo, Normal (Sobel gradient), Roughness, "
            "Metalness, Emissive, and orthographic Depth conditioning maps.<br/>"
            "<b>Stage 5 — Garland-Heckbert QEM Decimation:</b> Fundamental error quadrics (Q = sum(p p^T)) collapse redundant edges to "
            "reach game-ready polygon budgets while minimizing surface deviation.<br/>"
            "<b>Stage 6 — Engine Export & WebGL Viewer:</b> Exports standard .glb/.gltf/.obj assets and renders them in an interactive "
            "React Three Fiber (Three.js) studio with procedural PMREM environment lighting.",
            body_style,
        ),
        Paragraph("3. Quantitative Evaluation Summary", h1_style),
    ]

    summary_table = Table(
        [
            ["Metric", "Measured Value"],
            ["Assets Evaluated", f"{s['assets_evaluated']} diverse 3D archetypes"],
            ["Average Raw Polygon Count", f"{s['avg_raw_faces']:,.1f} faces"],
            ["Average QEM-Decimated Count", f"{s['avg_decimated_faces']:,.1f} faces"],
            ["Average Polygon Reduction", f"{s['avg_reduction_percent']:.2f}%"],
            ["Mean Surface Deviation", f"{s['avg_surface_error']:.5f} normalized units"],
            ["Mean Triangle Quality", f"{s['avg_triangle_quality']:.4f}"],
            ["Mean UV Atlas Utilization", f"{s['avg_uv_coverage'] * 100:.1f}%"],
            ["Average End-to-End Latency", f"{s['avg_total_time_ms']:.1f} ms"],
        ],
        colWidths=[3.0 * inch, 3.2 * inch],
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(summary_table)
    story.append(PageBreak())

    story.append(Paragraph("4. Per-Archetype Benchmark Table", h1_style))
    rows = [["Asset", "Archetype", "Raw", "QEM", "Red.%", "Error", "Time(ms)"]]
    for r in eval_data["records"]:
        rows.append(
            [
                r["label"],
                r["archetype"],
                f"{r['raw_faces']:,}",
                f"{r['decimated_faces']:,}",
                f"{r['reduction_percent']:.1f}%",
                f"{r['mean_surface_error']:.4f}",
                f"{r['total_time_ms']:.0f}",
            ]
        )
    detail_table = Table(rows, colWidths=[1.8 * inch, 0.85 * inch, 0.65 * inch, 0.65 * inch, 0.65 * inch, 0.7 * inch, 0.75 * inch])
    detail_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0369A1")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(detail_table)
    story.append(Spacer(1, 14))

    for chart_name, caption in [
        ("qem_polycount_comparison.png", "Figure 1: Raw vs QEM-Decimated Polygon Counts"),
        ("qem_fidelity_curve.png", "Figure 2: QEM Rate-Distortion Curve (Broadsword)"),
    ]:
        cpath = EVALUATION_DIR / "charts" / chart_name
        if cpath.exists():
            story.append(RLImage(str(cpath), width=6.2 * inch, height=2.9 * inch))
            story.append(Paragraph(f"<i>{caption}</i>", body_style))
            story.append(Spacer(1, 8))

    doc.build(story)


def _style_slide_bg(slide, hex_rgb: tuple[int, int, int] = (11, 17, 30)) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(*hex_rgb)


def _add_title_body_slide(prs: Presentation, title: str, bullets: list[str], subtitle: str | None = None) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _style_slide_bg(slide)

    tb = slide.shapes.add_textbox(Inches(0.7), Inches(0.45), Inches(11.9), Inches(0.9))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = RGBColor(56, 189, 248)

    if subtitle:
        sp = tf.add_paragraph()
        sp.text = subtitle
        sp.font.size = Pt(14)
        sp.font.color.rgb = RGBColor(148, 163, 184)

    body = slide.shapes.add_textbox(Inches(0.8), Inches(1.55), Inches(11.6), Inches(5.4))
    btf = body.text_frame
    btf.word_wrap = True
    for i, item in enumerate(bullets):
        bp = btf.paragraphs[0] if i == 0 else btf.add_paragraph()
        bp.text = f"•  {item}"
        bp.font.size = Pt(18)
        bp.space_after = Pt(14)
        bp.font.color.rgb = RGBColor(241, 245, 249)


def build_pptx_deck(eval_data: dict, out_path: Path) -> None:
    """Create a 9-slide widescreen PPTX presentation with live benchmark charts."""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Slide 1: Cover
    cover = prs.slides.add_slide(prs.slide_layouts[6])
    _style_slide_bg(cover, (9, 13, 22))
    tb = cover.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.3), Inches(3.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    p0.text = '"PolyGen": Generative Text-to-3D Asset Pipeline'
    p0.font.size = Pt(40)
    p0.font.bold = True
    p0.font.color.rgb = RGBColor(56, 189, 248)

    p1 = tf.add_paragraph()
    p1.text = "\nEnd-to-End Prompt-to-GLB Synthesis with UV Unwrapping, PBR Maps & QEM Decimation"
    p1.font.size = Pt(20)
    p1.font.color.rgb = RGBColor(226, 232, 240)

    p2 = tf.add_paragraph()
    p2.text = "\n\nInfotact Solutions  |  Generative AI Domain  |  Ref. No.: ITS/GAI/1318\nIntern: G Jnana Chaitanya Reddy  |  Team Group No 14"
    p2.font.size = Pt(15)
    p2.font.color.rgb = RGBColor(148, 163, 184)

    _add_title_body_slide(
        prs,
        "1. Problem Statement & Motivation",
        [
            "Manual 3D modeling in Blender/Maya requires hours of sculpting, UV unwrapping, and PBR texture painting.",
            "Indie game studios and XR creators face high bottlenecks populating rich 3D environments.",
            "PolyGen automates Text -> Mesh -> UV Atlas -> PBR Textures -> QEM Optimization -> .glb in seconds.",
            "Example target prompt: 'A rusted, medieval broadsword with a glowing blue sapphire in the hilt'.",
        ],
    )

    _add_title_body_slide(
        prs,
        "2. Six-Stage Multi-Model Architecture",
        [
            "Stage 1: PromptEngine — TF-IDF semantic retrieval + PBR material & emissive accent parsing.",
            "Stage 2: MeshGenerator — TripoSR/Shap-E adapter + multi-part 3D composer (non-blob topology).",
            "Stage 3: UV Unwrapper — Seam-split triplanar projection packed into padded material atlas tiles.",
            "Stage 4: Texture Synthesizer — Orthographic depth map + Albedo, Normal, Roughness, Metalness, Emissive.",
            "Stage 5: Mesh Optimizer — Garland-Heckbert Quadric Error Metrics (QEM) polygon decimation.",
            "Stage 6: Exporter & Studio — Binary .glb/.gltf + .obj/.mtl rendered in React Three Fiber.",
        ],
    )

    _add_title_body_slide(
        prs,
        "3. Geometry Synthesis & UV Atlas Strategy",
        [
            "Sub-mesh decomposition preserves sharp silhouettes across blade, fuller, crossguard, grip, pommel, and gem.",
            "Supports 10 distinct 3D archetypes (Broadsword, Chair, Drone, Potion, Helmet, Crate, Crystal, Shield, Lantern, Hammer).",
            "Each material key maps to an isolated padded region inside [0, 1]^2 UV space to prevent texture bleeding.",
            "Re-projects clean UVs after QEM decimation so PBR textures stay aligned at every triangle budget.",
        ],
    )

    _add_title_body_slide(
        prs,
        "4. Garland-Heckbert QEM Decimation Engine",
        [
            "Computes 4x4 fundamental error quadric Q_v = sum(p * p^T) per vertex from incident triangle planes.",
            "Maintains min-heap over candidate edge collapses minimizing v^T (Q_1 + Q_2) v.",
            "Decimates per-part proportionally while protecting small focal/emissive components (e.g., hilt sapphire).",
            "Quantifies surface fidelity using cKDTree mean surface deviation & 98th-percentile Hausdorff approximation.",
        ],
    )

    s = eval_data["summary"]
    _add_title_body_slide(
        prs,
        "5. Quantitative Model Evaluation Summary",
        [
            f"Evaluated {s['assets_evaluated']} distinct 3D archetypes end-to-end.",
            f"Polygon Reduction: {s['avg_raw_faces']:,.0f} raw faces -> {s['avg_decimated_faces']:,.0f} game-ready faces ({s['avg_reduction_percent']:.1f}% reduction).",
            f"Mean Surface Deviation: {s['avg_surface_error']:.5f} normalized units (tight silhouette preservation).",
            f"Mean Triangle Quality: {s['avg_triangle_quality']:.4f} | Mean UV Atlas Utilization: {s['avg_uv_coverage'] * 100:.1f}%.",
            f"Average End-to-End Pipeline Latency: {s['avg_total_time_ms']:.1f} ms on local CPU.",
        ],
    )

    for slide_title, chart_file in [
        ("6. Evaluation: Raw vs QEM-Decimated Polycount", "qem_polycount_comparison.png"),
        ("7. Evaluation: Stage Latency & QEM Rate-Distortion", "qem_fidelity_curve.png"),
    ]:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        _style_slide_bg(slide)
        tb = slide.shapes.add_textbox(Inches(0.7), Inches(0.35), Inches(11.9), Inches(0.75))
        p = tb.text_frame.paragraphs[0]
        p.text = slide_title
        p.font.size = Pt(26)
        p.font.bold = True
        p.font.color.rgb = RGBColor(56, 189, 248)

        cpath = EVALUATION_DIR / "charts" / chart_file
        if cpath.exists():
            slide.shapes.add_picture(str(cpath), Inches(1.1), Inches(1.25), width=Inches(11.1))

    _add_title_body_slide(
        prs,
        "8. Interactive WebGL Studio & Deployment",
        [
            "Frontend built with React 18, Vite, Three.js, @react-three/fiber, and @react-three/drei.",
            "Real-time WebSocket telemetry (/ws/generate) streams stage timings and metrics live.",
            "Interactive controls: Wireframe overlay, Grid, Auto-spin, Studio/Sunset/Night PMREM lighting, PBR map inspector.",
            "Hybrid GitHub Pages deployment includes a Browser Studio fallback with client-side GLTFExporter (.glb).",
        ],
    )

    prs.save(str(out_path))


if __name__ == "__main__":
    data = load_evaluation()
    build_pdf_report(data, DOCS_DIR / "PolyGen_Project_Report.pdf")
    build_pptx_deck(data, DOCS_DIR / "PolyGen_Presentation.pptx")
    print("Generated PolyGen_Project_Report.pdf and PolyGen_Presentation.pptx successfully.")
