"""End-to-end benchmark comparing brute-force, baseline, optimized, and blocking."""

from __future__ import annotations

import json
from pathlib import Path

from src.algorithms.pipeline import (
    detect_duplicates,
    detect_duplicates_brute_force,
    detect_structured_duplicates,
)
from src.optimization.optimized import detect_duplicates_optimized
from src.optimization.profiler import (
    generate_synthetic_documents,
    generate_synthetic_records,
    profile_callable,
)


def run_benchmark(
    sizes: tuple[int, ...] = (100, 500, 1000),
    max_brute_force_n: int = 500,
) -> list[dict[str, object]]:
    """Compare pipeline variants across dataset sizes using real measurements."""
    rows: list[dict[str, object]] = []

    for n in sizes:
        docs = generate_synthetic_documents(n=n, duplicate_ratio=0.2, seed=42)
        records = generate_synthetic_records(
            n=n, num_cities=max(5, n // 25), duplicate_ratio=0.2, seed=42
        )

        entry: dict[str, object] = {"n": n}

        if n <= max_brute_force_n:
            bf_res, bf_metrics = profile_callable(
                detect_duplicates_brute_force,
                docs,
                name=f"brute_force_n{n}",
                threshold=0.8,
            )
            entry["brute_force"] = bf_metrics.to_dict()
        else:
            bf_res = None
            entry["brute_force"] = None

        base_res, base_metrics = profile_callable(
            detect_duplicates,
            docs,
            name=f"lsh_baseline_n{n}",
            capture_cprofile=(n == 500),
            top_n=6,
            threshold=0.8,
            num_hashes=128,
            bands=16,
            seed=42,
        )
        opt_res, opt_metrics = profile_callable(
            detect_duplicates_optimized,
            docs,
            name=f"lsh_optimized_n{n}",
            threshold=0.8,
            num_hashes=128,
            bands=16,
            seed=42,
        )
        _, block_metrics = profile_callable(
            detect_structured_duplicates,
            records,
            name=f"blocking_jw_n{n}",
            blocking_key="city",
            compare_field="name",
            threshold=0.9,
            method="jaro_winkler",
        )

        entry["lsh_baseline"] = base_metrics.to_dict()
        entry["lsh_optimized"] = opt_metrics.to_dict()
        entry["blocking_jaro_winkler"] = block_metrics.to_dict()

        if bf_res is not None:
            bf_groups = {tuple(g["records"]) for g in bf_res["duplicate_groups"]}
            lsh_groups = {tuple(g["records"]) for g in base_res["duplicate_groups"]}
            entry["exact_group_match_vs_bf"] = bf_groups == lsh_groups

        assert opt_res == base_res
        rows.append(entry)

        bf_str = (
            f"{entry['brute_force']['elapsed_seconds']:.4f}s"  # type: ignore[index]
            if entry["brute_force"] is not None
            else "skipped"
        )
        print(
            f"n={n:4d} | bf={bf_str:>8s} | "
            f"lsh_base={base_metrics.elapsed_seconds:.4f}s "
            f"({base_metrics.peak_memory_kb:.1f} KiB) | "
            f"lsh_opt={opt_metrics.elapsed_seconds:.4f}s ({opt_metrics.peak_memory_kb:.1f} KiB) | "
            f"block_jw={block_metrics.elapsed_seconds:.4f}s"
        )

    return rows


if __name__ == "__main__":
    data = run_benchmark()
    out_dir = Path("experiments/results")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "pipeline_benchmark.json"
    out_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Saved: {out_file}")
