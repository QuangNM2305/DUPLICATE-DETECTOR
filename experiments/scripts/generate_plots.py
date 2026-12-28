"""Generate SVG comparison plots from measured benchmark JSON results."""

from __future__ import annotations

import json
from pathlib import Path


def _svg_bar_chart(
    title: str,
    y_label: str,
    categories: list[str],
    series: list[tuple[str, str, list[float]]],
    width: int = 720,
    height: int = 420,
) -> str:
    """Render a clean grouped bar chart as standalone SVG."""
    margin_left, margin_right, margin_top, margin_bottom = 80, 30, 60, 80
    plot_w = width - margin_left - margin_right
    plot_h = height - margin_top - margin_bottom

    max_val = max(
        (v for _, _, vals in series for v in vals),
        default=1.0,
    )
    max_val = max_val * 1.15 if max_val > 0 else 1.0

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        'viewBox="0 0 720 420" style="font-family: Arial, sans-serif; background: #ffffff;">',
        f'<text x="{width // 2}" y="30" text-anchor="middle" font-size="16" font-weight="bold" fill="#111827">{title}</text>',
        f'<text x="20" y="{margin_top + plot_h // 2}" text-anchor="middle" font-size="12" fill="#374151" '
        f'transform="rotate(-90 20 {margin_top + plot_h // 2})">{y_label}</text>',
    ]

    # Grid lines and y-axis ticks
    for tick_idx in range(6):
        frac = tick_idx / 5.0
        y = margin_top + plot_h - frac * plot_h
        val = frac * max_val
        lines.append(
            f'<line x1="{margin_left}" y1="{y:.1f}" x2="{margin_left + plot_w}" y2="{y:.1f}" '
            'stroke="#e5e7eb" stroke-width="1"/>'
        )
        lines.append(
            f'<text x="{margin_left - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="11" fill="#4b5563">'
            f'{val:,.0f}</text>'
        )

    # Axes
    lines.append(
        f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top + plot_h}" '
        'stroke="#374151" stroke-width="1.5"/>'
    )
    lines.append(
        f'<line x1="{margin_left}" y1="{margin_top + plot_h}" x2="{margin_left + plot_w}" '
        f'y2="{margin_top + plot_h}" stroke="#374151" stroke-width="1.5"/>'
    )

    num_cats = len(categories)
    num_series = len(series)
    group_w = plot_w / max(1, num_cats)
    bar_w = min(48.0, (group_w * 0.7) / max(1, num_series))

    for c_idx, cat in enumerate(categories):
        group_x = margin_left + c_idx * group_w + group_w * 0.15
        cx = margin_left + c_idx * group_w + group_w / 2.0
        lines.append(
            f'<text x="{cx:.1f}" y="{margin_top + plot_h + 22}" text-anchor="middle" '
            f'font-size="12" fill="#111827">{cat}</text>'
        )
        for s_idx, (_, color, vals) in enumerate(series):
            val = vals[c_idx]
            bar_h = (val / max_val) * plot_h
            bx = group_x + s_idx * (bar_w + 6)
            by = margin_top + plot_h - bar_h
            lines.append(
                f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
                f'fill="{color}" rx="3"/>'
            )
            lines.append(
                f'<text x="{bx + bar_w / 2:.1f}" y="{by - 5:.1f}" text-anchor="middle" '
                f'font-size="10" fill="#111827">{val:,.1f}</text>'
            )

    # Legend
    legend_x = margin_left
    legend_y = height - 22
    for s_idx, (label, color, _) in enumerate(series):
        lx = legend_x + s_idx * 200
        lines.append(
            f'<rect x="{lx}" y="{legend_y - 10}" width="12" height="12" fill="{color}" rx="2"/>'
        )
        lines.append(
            f'<text x="{lx + 18}" y="{legend_y}" font-size="12" fill="#111827">{label}</text>'
        )

    lines.append("</svg>")
    return "\n".join(lines)


def main() -> None:
    """Generate SVG plots from existing benchmark JSON files."""
    results_dir = Path("experiments/results")
    plots_dir = Path("experiments/plots")
    plots_dir.mkdir(parents=True, exist_ok=True)

    mh_data = json.loads((results_dir / "minhash_benchmark.json").read_text(encoding="utf-8"))
    mh_cats = [f"n={row['n']}" for row in mh_data]
    mh_base_mem = [float(row["baseline"]["peak_memory_kb"]) for row in mh_data]
    mh_opt_mem = [float(row["optimized"]["peak_memory_kb"]) for row in mh_data]
    (plots_dir / "minhash_memory_comparison.svg").write_text(
        _svg_bar_chart(
            title="MinHash Peak Memory: Baseline vs. Optimized (KiB)",
            y_label="Peak Memory (KiB)",
            categories=mh_cats,
            series=[
                ("Baseline list[int]", "#ef4444", mh_base_mem),
                ("Optimized array('Q')", "#10b981", mh_opt_mem),
            ],
        ),
        encoding="utf-8",
    )

    pipe_data = json.loads((results_dir / "pipeline_benchmark.json").read_text(encoding="utf-8"))
    pipe_bf_rows = [row for row in pipe_data if row.get("brute_force") is not None]
    pipe_cats = [f"n={row['n']}" for row in pipe_bf_rows]
    bf_cands = [float(row["brute_force"]["candidate_pairs"]) for row in pipe_bf_rows]
    lsh_cands = [float(row["lsh_baseline"]["candidate_pairs"]) for row in pipe_bf_rows]
    (plots_dir / "pipeline_candidates_comparison.svg").write_text(
        _svg_bar_chart(
            title="Candidate Pairs Generated: Brute-Force vs. LSH",
            y_label="Candidate Pairs",
            categories=pipe_cats,
            series=[
                ("Brute-Force O(n^2)", "#f59e0b", bf_cands),
                ("MinHash + LSH", "#3b82f6", lsh_cands),
            ],
        ),
        encoding="utf-8",
    )
    print("Generated SVG plots in experiments/plots/")


if __name__ == "__main__":
    main()
