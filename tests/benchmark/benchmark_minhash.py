"""Benchmark comparing baseline vs. optimized MinHash signature generation."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from src.algorithms.minhash import minhash
from src.algorithms.shingling import character_shingles
from src.optimization.optimized import minhash_batch_optimized
from src.optimization.profiler import generate_synthetic_documents, profile_callable


def run_benchmark(sizes: tuple[int, ...] = (100, 500, 1000)) -> list[dict[str, object]]:
    """Measure time and peak memory of baseline vs. optimized MinHash."""
    results: list[dict[str, object]] = []
    for n in sizes:
        docs = generate_synthetic_documents(n=n, duplicate_ratio=0.2, seed=42)
        shingle_sets = [character_shingles(d, k=3) for d in docs]

        _, base_metrics = profile_callable(
            lambda ss=shingle_sets: [minhash(s, num_hashes=128, seed=42) for s in ss],
            name=f"minhash_baseline_n{n}",
        )
        _, opt_metrics = profile_callable(
            minhash_batch_optimized,
            shingle_sets,
            num_hashes=128,
            seed=42,
            name=f"minhash_optimized_n{n}",
        )

        speedup = (
            base_metrics.elapsed_seconds / opt_metrics.elapsed_seconds
            if opt_metrics.elapsed_seconds > 0
            else 0.0
        )
        row: dict[str, object] = {
            "n": n,
            "baseline": base_metrics.to_dict(),
            "optimized": opt_metrics.to_dict(),
            "speedup": round(speedup, 2),
        }
        results.append(row)
        print(
            f"n={n:4d} | base={base_metrics.elapsed_seconds:.4f}s "
            f"({base_metrics.peak_memory_kb:.1f} KiB) | "
            f"opt={opt_metrics.elapsed_seconds:.4f}s "
            f"({opt_metrics.peak_memory_kb:.1f} KiB) | "
            f"speedup={speedup:.2f}x"
        )
    return results


if __name__ == "__main__":
    data = run_benchmark()
    out_dir = Path("experiments/results")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "minhash_benchmark.json"
    out_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Saved: {out_file}")
    sys.exit(0)
