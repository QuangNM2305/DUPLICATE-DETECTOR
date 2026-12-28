"""N3 verification script: Bloom Filter with n = 1,000,000 items."""

from __future__ import annotations

import json
from pathlib import Path
import time

from core.bloom_filter import BloomFilter


def main() -> None:
    n = 1_000_000
    target_fp = 0.01
    bf = BloomFilter.from_capacity(expected_items=n, false_positive_rate=target_fp)

    t0 = time.perf_counter()
    for i in range(n):
        bf.add(f"item_{i}")
    insert_s = time.perf_counter() - t0

    # Verify 0 false negatives on a 10,000-item sample.
    fn = sum(1 for i in range(0, n, 100) if not bf.contains(f"item_{i}"))

    # Measure empirical false positive rate on 100,000 unseen items.
    test_neg = 100_000
    t1 = time.perf_counter()
    fp_count = sum(1 for i in range(n, n + test_neg) if bf.contains(f"item_{i}"))
    query_s = time.perf_counter() - t1

    empirical_fp = fp_count / test_neg
    theoretical_fp = bf.theoretical_fp_rate()
    rel_error = abs(empirical_fp - theoretical_fp) / max(theoretical_fp, 1e-12)

    result = {
        "n": n,
        "bit_size": bf.bit_size,
        "memory_mb": round(bf.bit_size / 8 / (1024 * 1024), 2),
        "num_hashes": bf.num_hashes,
        "insert_seconds": round(insert_s, 3),
        "query_100k_seconds": round(query_s, 3),
        "false_negatives": fn,
        "empirical_fp_rate": round(empirical_fp, 6),
        "theoretical_fp_rate": round(theoretical_fp, 6),
        "relative_error_pct": round(rel_error * 100, 2),
        "within_10pct_criterion": rel_error <= 0.10,
    }
    out_path = Path("experiments/results/bloom_n3_benchmark.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
