# PolyGen Model Evaluation & Quantitative Benchmark Report

**Generated:** 2026-12-08T05:07:19.072410+00:00  
**Assets Evaluated:** 8 diverse 3D archetypes

## Executive Summary

| Metric | Value |
|---|---|
| Average Raw Polygon Count | 4,520.0 faces |
| Average QEM-Decimated Polygon Count | 2,184.9 faces |
| Average Polygon Reduction | 31.83% |
| Mean Surface Deviation (Normalized Units) | 0.02021 |
| Mean Triangle Quality Score | 0.6227 |
| Mean UV Atlas Utilization | 96.00% |
| Average End-to-End Pipeline Time | 1717.69 ms |

## Per-Asset Benchmark Results

| Asset | Archetype | Raw Faces | Decimated Faces | Reduction (%) | Mean Surface Error | Triangle Quality | UV Coverage | Total Time (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Medieval Sapphire Broadsword | `broadsword` | 8,832 | 2,399 | 72.8% | 0.00426 | 0.7155 | 96.0% | 2857.4 |
| Tavern Oak Chair | `chair` | 1,552 | 1,552 | 0.0% | 0.01625 | 0.6375 | 96.0% | 501.4 |
| Cyberpunk Recon Drone | `drone` | 8,736 | 2,793 | 68.0% | 0.01046 | 0.5291 | 96.0% | 3959.9 |
| Arcane Emerald Potion | `potion` | 6,912 | 2,187 | 68.4% | 0.01781 | 0.5876 | 96.0% | 2605.6 |
| Paladin War Helmet | `helmet` | 3,744 | 2,414 | 35.5% | 0.02890 | 0.6974 | 96.0% | 1935.5 |
| Quantum Supply Crate | `crate` | 1,536 | 1,536 | 0.0% | 0.04873 | 0.6411 | 96.0% | 435.0 |
| Arcane Quartz Cluster | `crystal` | 2,240 | 2,197 | 1.9% | 0.01783 | 0.7414 | 96.0% | 600.0 |
| Dwarven Rune Warhammer | `hammer` | 2,608 | 2,401 | 7.9% | 0.01740 | 0.4317 | 96.0% | 846.7 |

## QEM Rate-Distortion Sweep (Broadsword)

| Target Faces | Actual Decimated Faces | Reduction (%) | Mean Surface Error | 98th-Pct Hausdorff | Triangle Quality |
|---:|---:|---:|---:|---:|---:|
| 12,000 | 8,832 | 0.0% | 0.00445 | 0.00980 | 0.7846 |
| 8,000 | 7,997 | 9.4% | 0.00439 | 0.00991 | 0.7908 |
| 5,000 | 4,993 | 43.5% | 0.00442 | 0.01008 | 0.7396 |
| 3,000 | 2,993 | 66.1% | 0.00446 | 0.00996 | 0.7309 |
| 1,500 | 1,493 | 83.1% | 0.00485 | 0.01188 | 0.6585 |

## Generated Evaluation Charts

- `evaluation/charts/qem_polycount_comparison.png`
- `evaluation/charts/pipeline_latency_breakdown.png`
- `evaluation/charts/qem_fidelity_curve.png`
