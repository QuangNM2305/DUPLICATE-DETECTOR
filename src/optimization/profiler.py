"""Profiling utilities using time.perf_counter, cProfile, and tracemalloc."""

from __future__ import annotations

import cProfile
import io
import pstats
import random
import time
import tracemalloc
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass(slots=True)
class ProfileResult:
    """Measured runtime, memory, and workload metrics for a single run."""

    name: str
    elapsed_seconds: float
    peak_memory_bytes: int
    candidate_pairs: int = 0
    duplicate_groups: int = 0
    duplicate_count: int = 0
    top_hotspots: list[str] = field(default_factory=list)

    @property
    def peak_memory_kb(self) -> float:
        """Peak traced memory in kilobytes (KiB)."""
        return self.peak_memory_bytes / 1024.0

    def to_dict(self) -> dict[str, Any]:
        """Serialize metrics to a JSON-compatible dictionary."""
        return {
            "name": self.name,
            "elapsed_seconds": round(self.elapsed_seconds, 6),
            "peak_memory_bytes": self.peak_memory_bytes,
            "peak_memory_kb": round(self.peak_memory_kb, 2),
            "candidate_pairs": self.candidate_pairs,
            "duplicate_groups": self.duplicate_groups,
            "duplicate_count": self.duplicate_count,
            "top_hotspots": self.top_hotspots,
        }


def format_cprofile_stats(
    profiler: cProfile.Profile,
    top_n: int = 8,
) -> list[str]:
    """Return top ``top_n`` lines from a cProfile run sorted by cumulative time."""
    stream = io.StringIO()
    stats = pstats.Stats(profiler, stream=stream).sort_stats("cumtime")
    stats.print_stats(top_n)
    lines = [line.strip() for line in stream.getvalue().splitlines() if line.strip()]
    return lines


def profile_callable(
    func: Callable[..., Any],
    *args: Any,
    name: str = "run",
    capture_cprofile: bool = False,
    top_n: int = 8,
    **kwargs: Any,
) -> tuple[Any, ProfileResult]:
    """Execute ``func(*args, **kwargs)`` while measuring wall time and peak memory.

    Args:
        func: Callable to profile.
        *args: Positional arguments forwarded to ``func``.
        name: Label for the resulting :class:`ProfileResult`.
        capture_cprofile: When ``True``, also record ``cProfile`` hotspots.
        top_n: Number of cProfile output lines to retain.
        **kwargs: Keyword arguments forwarded to ``func``.

    Returns:
        Tuple ``(return_value, ProfileResult)``.
    """
    profiler: cProfile.Profile | None = cProfile.Profile() if capture_cprofile else None

    tracemalloc.start()
    start = time.perf_counter()
    try:
        if profiler is not None:
            profiler.enable()
        result = func(*args, **kwargs)
    finally:
        if profiler is not None:
            profiler.disable()
        elapsed = time.perf_counter() - start
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

    candidate_pairs = 0
    duplicate_groups = 0
    duplicate_count = 0
    if isinstance(result, dict):
        candidate_pairs = int(result.get("candidate_pairs", 0))
        groups = result.get("duplicate_groups", [])
        if isinstance(groups, list):
            duplicate_groups = len(groups)
        duplicate_count = int(result.get("duplicate_count", 0))

    hotspots = format_cprofile_stats(profiler, top_n=top_n) if profiler else []
    metrics = ProfileResult(
        name=name,
        elapsed_seconds=elapsed,
        peak_memory_bytes=peak_bytes,
        candidate_pairs=candidate_pairs,
        duplicate_groups=duplicate_groups,
        duplicate_count=duplicate_count,
        top_hotspots=hotspots,
    )
    return result, metrics


_VOCABULARY: tuple[str, ...] = (
    "hệ thống",
    "phát hiện",
    "tài liệu",
    "trùng lặp",
    "thuật toán",
    "minhash",
    "lsh",
    "dữ liệu",
    "tối ưu",
    "hiệu năng",
    "routeopt",
    "graph",
    "cluster",
    "vector",
    "shingle",
    "similarity",
    "blocking",
    "index",
    "bucket",
    "signature",
)


def generate_synthetic_documents(
    n: int,
    duplicate_ratio: float = 0.2,
    seed: int = 42,
) -> list[str]:
    """Generate ``n`` deterministic synthetic Vietnamese/English documents.

    A fraction ``duplicate_ratio`` of documents are near-duplicates created by
    appending/tweaking a small suffix of an earlier document.
    """
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    if not (0.0 <= duplicate_ratio <= 1.0):
        raise ValueError(
            f"duplicate_ratio must be in [0.0, 1.0], got {duplicate_ratio}"
        )

    rng = random.Random(seed)
    docs: list[str] = []
    num_unique = max(1, int(round(n * (1.0 - duplicate_ratio)))) if n > 0 else 0

    for idx in range(num_unique):
        words = rng.choices(_VOCABULARY, k=10)
        docs.append(f"doc{idx} " + " ".join(words))

    for dup_idx in range(n - num_unique):
        base = docs[dup_idx % num_unique]
        docs.append(f"{base}!" if dup_idx % 2 == 0 else f"{base} v2")

    rng.shuffle(docs)
    return docs


def generate_synthetic_records(
    n: int,
    num_cities: int = 20,
    duplicate_ratio: float = 0.2,
    seed: int = 42,
) -> list[dict[str, str]]:
    """Generate ``n`` deterministic structured records for blocking benchmarks."""
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    if num_cities < 1:
        raise ValueError(f"num_cities must be a positive integer, got {num_cities}")
    if not (0.0 <= duplicate_ratio <= 1.0):
        raise ValueError(
            f"duplicate_ratio must be in [0.0, 1.0], got {duplicate_ratio}"
        )

    rng = random.Random(seed)
    cities = [f"city_{i:02d}" for i in range(num_cities)]
    records: list[dict[str, str]] = []
    num_unique = max(1, int(round(n * (1.0 - duplicate_ratio)))) if n > 0 else 0

    for idx in range(num_unique):
        city = rng.choice(cities)
        records.append({"city": city, "name": f"Nguyen Van User {idx:05d}"})

    for dup_idx in range(n - num_unique):
        base = records[dup_idx % num_unique]
        records.append({"city": base["city"], "name": base["name"] + "a"})

    rng.shuffle(records)
    return records
