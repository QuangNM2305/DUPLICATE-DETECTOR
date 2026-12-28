"""Runtime and Python-allocation benchmark against the brute-force baseline."""

from __future__ import annotations

import time
import tracemalloc
from typing import Any

from .core import detect_duplicates
from .synthetic import generate_synthetic_dataset


def _pair_keys(pairs: list[Any]) -> set[tuple[str, str]]:
    return {(pair.left_id, pair.right_id) for pair in pairs}


def _elapsed_ms(function, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        function()
        samples.append((time.perf_counter() - start) * 1000)
    return sum(samples) / len(samples)


def _peak_memory_kb(function) -> float:
    tracemalloc.start()
    try:
        function()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return peak / 1024


def run_benchmark(
    sizes: list[int] | tuple[int, ...] = (100, 250, 500),
    threshold: float = 0.8,
    duplicate_rate: float = 0.2,
    seed: int = 42,
    repeats: int = 2,
) -> list[dict[str, float | int]]:
    """Benchmark both methods and verify that they produce identical pairs."""
    if repeats < 1:
        raise ValueError("repeats phải >= 1.")
    results: list[dict[str, float | int]] = []
    for size in sizes:
        rows = generate_synthetic_dataset(size, duplicate_rate, seed, words_per_doc=18)
        optimized_call = lambda: detect_duplicates(rows, threshold, method="optimized")
        brute_call = lambda: detect_duplicates(rows, threshold, method="brute_force")

        optimized_records, optimized_pairs = optimized_call()
        brute_records, brute_pairs = brute_call()
        if _pair_keys(optimized_pairs) != _pair_keys(brute_pairs):
            raise RuntimeError(f"Hai phương pháp cho kết quả khác nhau tại N={size}.")

        optimized_ms = _elapsed_ms(optimized_call, repeats)
        brute_ms = _elapsed_ms(brute_call, repeats)
        optimized_memory_kb = _peak_memory_kb(optimized_call)
        brute_memory_kb = _peak_memory_kb(brute_call)
        results.append(
            {
                "records": size,
                "duplicate_pairs": len(optimized_pairs),
                "optimized_ms": round(optimized_ms, 3),
                "brute_force_ms": round(brute_ms, 3),
                "speedup": round(brute_ms / optimized_ms, 3) if optimized_ms else 0.0,
                "optimized_peak_kb": round(optimized_memory_kb, 2),
                "brute_force_peak_kb": round(brute_memory_kb, 2),
            }
        )
    return results
