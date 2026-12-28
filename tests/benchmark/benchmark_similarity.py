"""Benchmark comparing Levenshtein vs. Jaro-Winkler pair scoring."""

from __future__ import annotations

import json
from pathlib import Path

from src.algorithms.jaro_winkler import jaro_winkler
from src.algorithms.levenshtein import normalized_levenshtein
from src.optimization.profiler import generate_synthetic_records, profile_callable


def run_benchmark(num_pairs: int = 2000) -> list[dict[str, object]]:
    """Measure runtime and peak memory on synthetic string pairs."""
    records = generate_synthetic_records(n=num_pairs, num_cities=10, seed=42)
    pairs = [
        (records[i]["name"], records[(i + 1) % len(records)]["name"])
        for i in range(num_pairs)
    ]

    _, lev_metrics = profile_callable(
        lambda: [normalized_levenshtein(a, b) for a, b in pairs],
        name=f"levenshtein_{num_pairs}_pairs",
    )
    _, jw_metrics = profile_callable(
        lambda: [jaro_winkler(a, b) for a, b in pairs],
        name=f"jaro_winkler_{num_pairs}_pairs",
    )

    results: list[dict[str, object]] = [
        {"algorithm": "normalized_levenshtein", **lev_metrics.to_dict()},
        {"algorithm": "jaro_winkler", **jw_metrics.to_dict()},
    ]
    for item in results:
        print(
            f"{item['algorithm']:24s} | time={item['elapsed_seconds']:.4f}s | "
            f"peak={item['peak_memory_kb']:.1f} KiB"
        )
    return results


if __name__ == "__main__":
    data = run_benchmark()
    out_dir = Path("experiments/results")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "similarity_benchmark.json"
    out_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Saved: {out_file}")
