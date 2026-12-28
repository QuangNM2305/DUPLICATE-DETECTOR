"""Unit tests for src.optimization.profiler and src.optimization.optimized."""

from __future__ import annotations

from array import array

import pytest

from src.algorithms.lsh import lsh
from src.algorithms.minhash import minhash
from src.algorithms.pipeline import detect_duplicates
from src.algorithms.shingling import character_shingles
from src.optimization.optimized import (
    detect_duplicates_optimized,
    lsh_optimized,
    minhash_batch_optimized,
)
from src.optimization.profiler import (
    generate_synthetic_documents,
    generate_synthetic_records,
    profile_callable,
)


class TestOptimizedMinHashAndLSH:
    """Tests ensuring optimized implementations match baseline semantics."""

    def test_minhash_batch_matches_baseline_exactly(self) -> None:
        docs = [
            "hệ thống phát hiện tài liệu trùng lặp",
            "hệ thống phát hiện tài liệu trùng lặp!",
            "",
            "completely different text about graphs",
        ]
        shingle_sets = [character_shingles(d, k=3) for d in docs]
        baseline_sigs = [minhash(s, num_hashes=64, seed=42) for s in shingle_sets]
        opt_sigs = minhash_batch_optimized(shingle_sets, num_hashes=64, seed=42)

        assert len(opt_sigs) == len(baseline_sigs)
        for b_sig, o_sig in zip(baseline_sigs, opt_sigs):
            assert isinstance(o_sig, array)
            assert o_sig.typecode == "Q"
            assert list(o_sig) == b_sig

    def test_minhash_batch_empty_and_invalid(self) -> None:
        assert minhash_batch_optimized([], num_hashes=64, seed=42) == []
        with pytest.raises(ValueError, match="positive integer"):
            minhash_batch_optimized([{"a"}], num_hashes=0)

    def test_lsh_optimized_matches_baseline_exactly(self) -> None:
        docs = [
            "duplicate document alpha beta gamma",
            "duplicate document alpha beta gamma!",
            "unique unrelated sentence one two three",
        ]
        shingle_sets = [character_shingles(d, k=3) for d in docs]
        baseline_sigs = [minhash(s, num_hashes=128, seed=42) for s in shingle_sets]
        opt_sigs = minhash_batch_optimized(shingle_sets, num_hashes=128, seed=42)

        assert lsh_optimized(opt_sigs, bands=16) == lsh(baseline_sigs, bands=16)
        assert lsh_optimized([], bands=16) == set()

    def test_lsh_optimized_invalid_inputs(self) -> None:
        with pytest.raises(ValueError, match="positive integer"):
            lsh_optimized([array("Q", [1, 2])], bands=0)
        with pytest.raises(ValueError, match="non-empty"):
            lsh_optimized([array("Q")], bands=1)
        with pytest.raises(ValueError, match="inconsistent signature length"):
            lsh_optimized([array("Q", [1, 2]), array("Q", [1])], bands=2)
        with pytest.raises(ValueError, match="divisible"):
            lsh_optimized([array("Q", [1, 2, 3])], bands=2)

    def test_detect_duplicates_optimized_matches_baseline(self) -> None:
        docs = generate_synthetic_documents(n=40, duplicate_ratio=0.3, seed=42)
        base = detect_duplicates(docs, threshold=0.8, num_hashes=128, bands=16, seed=42)
        opt = detect_duplicates_optimized(
            docs, threshold=0.8, num_hashes=128, bands=16, seed=42
        )
        assert opt == base

    def test_detect_duplicates_optimized_edge_cases(self) -> None:
        assert detect_duplicates_optimized([]) == {
            "duplicate_groups": [],
            "total_records": 0,
            "duplicate_count": 0,
            "candidate_pairs": 0,
        }
        assert detect_duplicates_optimized(["only one"]) == {
            "duplicate_groups": [],
            "total_records": 1,
            "duplicate_count": 0,
            "candidate_pairs": 0,
        }
        with pytest.raises(ValueError, match="threshold must be in"):
            detect_duplicates_optimized(["a", "b"], threshold=-0.5)


class TestProfilerAndGenerators:
    """Tests for profiling helpers and synthetic data generators."""

    def test_profile_callable_with_and_without_cprofile(self) -> None:
        docs = generate_synthetic_documents(n=20, duplicate_ratio=0.25, seed=7)
        result, metrics = profile_callable(
            detect_duplicates_optimized,
            docs,
            name="opt_20",
            capture_cprofile=True,
            top_n=5,
            threshold=0.8,
        )
        assert result["total_records"] == 20
        assert metrics.name == "opt_20"
        assert metrics.elapsed_seconds >= 0.0
        assert metrics.peak_memory_bytes > 0
        assert metrics.peak_memory_kb > 0.0
        assert len(metrics.top_hotspots) > 0
        serialized = metrics.to_dict()
        assert serialized["name"] == "opt_20"
        assert "elapsed_seconds" in serialized

        _, metrics_plain = profile_callable(lambda x: x + 1, 5, name="simple")
        assert metrics_plain.candidate_pairs == 0
        assert metrics_plain.top_hotspots == []

    def test_generators_and_validation(self) -> None:
        assert generate_synthetic_documents(0) == []
        assert generate_synthetic_records(0) == []
        recs = generate_synthetic_records(20, num_cities=5, duplicate_ratio=0.2, seed=42)
        assert len(recs) == 20
        assert all("city" in r and "name" in r for r in recs)

        with pytest.raises(ValueError, match="non-negative"):
            generate_synthetic_documents(-1)
        with pytest.raises(ValueError, match="duplicate_ratio"):
            generate_synthetic_documents(10, duplicate_ratio=1.5)
        with pytest.raises(ValueError, match="non-negative"):
            generate_synthetic_records(-1)
        with pytest.raises(ValueError, match="positive integer"):
            generate_synthetic_records(10, num_cities=0)
        with pytest.raises(ValueError, match="duplicate_ratio"):
            generate_synthetic_records(10, duplicate_ratio=-0.1)
