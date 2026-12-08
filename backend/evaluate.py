"""Automated benchmark suite for PolyGen: runs pipeline evaluations and generates charts/reports."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from backend.config import EVALUATION_DIR
from backend.pipeline.orchestrator import PolyGenOrchestrator
from backend.schemas import GenerateRequest

BENCHMARK_PROMPTS = [
    ("Medieval Sapphire Broadsword", "A rusted, medieval broadsword with a glowing blue sapphire in the hilt", "medieval", 2400),
    ("Tavern Oak Chair", "A carved wooden medieval tavern chair with forged iron corner rivets", "medieval", 2200),
    ("Cyberpunk Recon Drone", "A futuristic stealth titanium quadcopter drone with glowing cyan optical sensor", "sci_fi", 2800),
    ("Arcane Emerald Potion", "A glowing emerald magic potion flask with ornate gold collar and oak cork", "stylized", 2200),
    ("Paladin War Helmet", "A knight forged steel helmet with golden crest and glowing amber visor", "medieval", 2400),
    ("Quantum Supply Crate", "A sci-fi dark titanium cargo crate with glowing purple energy strips", "sci_fi", 2000),
    ("Arcane Quartz Cluster", "A glowing violet crystal shard cluster emerging from carved stone", "stylized", 2200),
    ("Dwarven Rune Warhammer", "A forged steel warhammer with glowing cyan rune core and oak haft", "medieval", 2400),
]


async def run_benchmarks() -> dict:
    """Execute end-to-end pipeline across diverse 3D prompts and record metrics."""
    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    charts_dir = EVALUATION_DIR / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="polygen_eval_") as tmp:
        orch = PolyGenOrchestrator(output_root=Path(tmp))
        records: list[dict] = []

        for idx, (label, prompt, style, target_poly) in enumerate(BENCHMARK_PROMPTS, start=1):
            req = GenerateRequest(
                prompt=prompt,
                target_polycount=target_poly,
                texture_resolution=512,
                style=style,  # type: ignore[arg-type]
                seed=100 + idx,
            )
            res = await orch.run(req, job_id=f"eval_{idx:02d}")
            records.append(
                {
                    "label": label,
                    "prompt": prompt,
                    "archetype": res.blueprint.archetype,
                    "style": style,
                    "semantic_similarity": res.blueprint.semantic_similarity,
                    "raw_vertices": res.raw_mesh_stats.vertices,
                    "raw_faces": res.qem_report.raw_faces,
                    "decimated_faces": res.qem_report.decimated_faces,
                    "target_faces": res.qem_report.target_faces,
                    "reduction_percent": res.qem_report.reduction_percent,
                    "mean_surface_error": res.qem_report.mean_surface_error,
                    "hausdorff_approx": res.qem_report.hausdorff_approx,
                    "mean_triangle_quality": res.qem_report.mean_triangle_quality,
                    "uv_coverage": res.optimized_mesh_stats.uv_coverage,
                    "stage_timings_ms": res.stage_timings_ms,
                    "total_time_ms": res.total_time_ms,
                }
            )

        # QEM sweep on Broadsword across multiple target polycounts
        qem_sweep: list[dict] = []
        for target in (12000, 8000, 5000, 3000, 1500):
            req = GenerateRequest(
                prompt="A rusted, medieval broadsword with a glowing blue sapphire in the hilt",
                target_polycount=target,
                texture_resolution=256,
                style="medieval",
                seed=42,
            )
            res = await orch.run(req, job_id=f"sweep_{target}")
            qem_sweep.append(
                {
                    "target_faces": target,
                    "decimated_faces": res.qem_report.decimated_faces,
                    "reduction_percent": res.qem_report.reduction_percent,
                    "mean_surface_error": res.qem_report.mean_surface_error,
                    "hausdorff_approx": res.qem_report.hausdorff_approx,
                    "mean_triangle_quality": res.qem_report.mean_triangle_quality,
                }
            )

    summary = {
        "assets_evaluated": len(records),
        "avg_raw_faces": round(float(np.mean([r["raw_faces"] for r in records])), 1),
        "avg_decimated_faces": round(float(np.mean([r["decimated_faces"] for r in records])), 1),
        "avg_reduction_percent": round(float(np.mean([r["reduction_percent"] for r in records])), 2),
        "avg_surface_error": round(float(np.mean([r["mean_surface_error"] for r in records])), 5),
        "avg_triangle_quality": round(float(np.mean([r["mean_triangle_quality"] for r in records])), 4),
        "avg_uv_coverage": round(float(np.mean([r["uv_coverage"] for r in records])), 4),
        "avg_total_time_ms": round(float(np.mean([r["total_time_ms"] for r in records])), 2),
    }

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "records": records,
        "qem_sweep": qem_sweep,
    }

    (EVALUATION_DIR / "evaluation_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    _generate_charts(records, qem_sweep, charts_dir)
    _write_markdown_report(payload, EVALUATION_DIR / "evaluation_report.md")
    return payload


def _generate_charts(records: list[dict], qem_sweep: list[dict], charts_dir: Path) -> None:
    plt.style.use("dark_background")

    # 1. Raw vs QEM-Decimated Polygon Counts
    labels = [r["label"] for r in records]
    raw_f = [r["raw_faces"] for r in records]
    dec_f = [r["decimated_faces"] for r in records]
    x = np.arange(len(labels))
    w = 0.38

    fig, ax = plt.subplots(figsize=(11, 5.2), dpi=150)
    ax.bar(x - w / 2, raw_f, width=w, label="Raw Generated Faces", color="#38BDF8")
    ax.bar(x + w / 2, dec_f, width=w, label="QEM Decimated Faces", color="#34D399")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=22, ha="right", fontsize=9)
    ax.set_ylabel("Triangle Face Count")
    ax.set_title("PolyGen Geometry Optimization: Raw vs QEM-Decimated Polycount")
    ax.legend()
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(charts_dir / "qem_polycount_comparison.png")
    plt.close(fig)

    # 2. Stage Latency Breakdown
    stage_keys = list(records[0]["stage_timings_ms"].keys())
    stage_means = [float(np.mean([r["stage_timings_ms"][k] for r in records])) for k in stage_keys]

    fig, ax = plt.subplots(figsize=(9.5, 4.8), dpi=150)
    colors = ["#818CF8", "#38BDF8", "#2DD4BF", "#FBBF24", "#F472B6", "#34D399"]
    bars = ax.barh(stage_keys, stage_means, color=colors[: len(stage_keys)])
    ax.set_xlabel("Mean Stage Execution Time (ms)")
    ax.set_title("PolyGen 6-Stage Pipeline Latency Breakdown (Local CPU)")
    ax.grid(axis="x", alpha=0.2)
    for bar, val in zip(bars, stage_means):
        ax.text(val + max(stage_means) * 0.02, bar.get_y() + bar.get_height() / 2, f"{val:.1f} ms", va="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(charts_dir / "pipeline_latency_breakdown.png")
    plt.close(fig)

    # 3. QEM Polycount vs Surface Error Sweep
    targets = [s["decimated_faces"] for s in qem_sweep]
    mean_err = [s["mean_surface_error"] for s in qem_sweep]
    haus = [s["hausdorff_approx"] for s in qem_sweep]

    fig, ax = plt.subplots(figsize=(8.8, 4.6), dpi=150)
    ax.plot(targets, mean_err, marker="o", linewidth=2.2, color="#34D399", label="Mean Surface Error")
    ax.plot(targets, haus, marker="s", linewidth=2.0, linestyle="--", color="#F59E0B", label="98th-Pct Hausdorff Approx")
    ax.invert_xaxis()
    ax.set_xlabel("Decimated Polygon Count (High -> Low)")
    ax.set_ylabel("Geometric Deviation (Normalized Units)")
    ax.set_title("QEM Rate-Distortion Curve (Medieval Sapphire Broadsword)")
    ax.legend()
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(charts_dir / "qem_fidelity_curve.png")
    plt.close(fig)


def _write_markdown_report(payload: dict, path: Path) -> None:
    s = payload["summary"]
    lines = [
        "# PolyGen Model Evaluation & Quantitative Benchmark Report",
        "",
        f"**Generated:** {payload['generated_at']}  ",
        f"**Assets Evaluated:** {s['assets_evaluated']} diverse 3D archetypes",
        "",
        "## Executive Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Average Raw Polygon Count | {s['avg_raw_faces']:,.1f} faces |",
        f"| Average QEM-Decimated Polygon Count | {s['avg_decimated_faces']:,.1f} faces |",
        f"| Average Polygon Reduction | {s['avg_reduction_percent']:.2f}% |",
        f"| Mean Surface Deviation (Normalized Units) | {s['avg_surface_error']:.5f} |",
        f"| Mean Triangle Quality Score | {s['avg_triangle_quality']:.4f} |",
        f"| Mean UV Atlas Utilization | {s['avg_uv_coverage'] * 100:.2f}% |",
        f"| Average End-to-End Pipeline Time | {s['avg_total_time_ms']:.2f} ms |",
        "",
        "## Per-Asset Benchmark Results",
        "",
        "| Asset | Archetype | Raw Faces | Decimated Faces | Reduction (%) | Mean Surface Error | Triangle Quality | UV Coverage | Total Time (ms) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in payload["records"]:
        lines.append(
            f"| {r['label']} | `{r['archetype']}` | {r['raw_faces']:,} | {r['decimated_faces']:,} | "
            f"{r['reduction_percent']:.1f}% | {r['mean_surface_error']:.5f} | {r['mean_triangle_quality']:.4f} | "
            f"{r['uv_coverage'] * 100:.1f}% | {r['total_time_ms']:.1f} |"
        )

    lines.extend(
        [
            "",
            "## QEM Rate-Distortion Sweep (Broadsword)",
            "",
            "| Target Faces | Actual Decimated Faces | Reduction (%) | Mean Surface Error | 98th-Pct Hausdorff | Triangle Quality |",
            "|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in payload["qem_sweep"]:
        lines.append(
            f"| {row['target_faces']:,} | {row['decimated_faces']:,} | {row['reduction_percent']:.1f}% | "
            f"{row['mean_surface_error']:.5f} | {row['hausdorff_approx']:.5f} | {row['mean_triangle_quality']:.4f} |"
        )

    lines.extend(
        [
            "",
            "## Generated Evaluation Charts",
            "",
            "- `evaluation/charts/qem_polycount_comparison.png`",
            "- `evaluation/charts/pipeline_latency_breakdown.png`",
            "- `evaluation/charts/qem_fidelity_curve.png`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    result = asyncio.run(run_benchmarks())
    print(json.dumps(result["summary"], indent=2))
