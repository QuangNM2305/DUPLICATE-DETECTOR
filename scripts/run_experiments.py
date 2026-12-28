from __future__ import annotations

import csv
from pathlib import Path
import sys

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dupdetect.benchmark import run_benchmark


def save_charts(rows: list[dict[str, float | int]], output_dir: Path) -> None:
    sizes = [int(row["records"]) for row in rows]

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(sizes, [float(row["optimized_ms"]) for row in rows], marker="o", label="Inverted Index")
    ax.plot(sizes, [float(row["brute_force_ms"]) for row in rows], marker="o", label="Brute-force")
    ax.set_title("Runtime comparison")
    ax.set_xlabel("Number of records")
    ax.set_ylabel("Runtime (ms)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "benchmark_time.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(sizes, [float(row["optimized_peak_kb"]) for row in rows], marker="o", label="Inverted Index")
    ax.plot(sizes, [float(row["brute_force_peak_kb"]) for row in rows], marker="o", label="Brute-force")
    ax.set_title("Peak Python allocation comparison")
    ax.set_xlabel("Number of records")
    ax.set_ylabel("Peak allocation (KiB)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "benchmark_memory.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar([str(size) for size in sizes], [float(row["speedup"]) for row in rows])
    ax.axhline(1.0, linestyle="--", linewidth=1, label="Equal runtime")
    ax.set_title("Speedup: brute-force / Inverted Index")
    ax.set_xlabel("Number of records")
    ax.set_ylabel("Speedup (×)")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "benchmark_speedup.png", dpi=160)
    plt.close(fig)


def main() -> None:
    output_dir = ROOT / "outputs"
    output_dir.mkdir(exist_ok=True)
    rows = run_benchmark(sizes=[100, 250, 500], threshold=0.75, duplicate_rate=0.2, seed=42, repeats=2)
    output_path = output_dir / "benchmark_results.csv"
    with output_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    save_charts(rows, output_dir)
    print(f"Đã ghi kết quả: {output_path}")
    print(f"Đã ghi biểu đồ trong: {output_dir}")
    for row in rows:
        print(row)


if __name__ == "__main__":
    main()
