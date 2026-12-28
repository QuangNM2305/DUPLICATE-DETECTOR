"""Unit and property-based tests for src.algorithms.minhash."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from src.algorithms.minhash import (
    EMPTY_SIGNATURE_VALUE,
    MERSENNE_PRIME,
    estimate_jaccard,
    exact_jaccard,
    generate_hash_coefficients,
    minhash,
)
from src.algorithms.shingling import character_shingles


class TestExactJaccard:
    """Tests for exact_jaccard."""

    def test_empty_sets(self) -> None:
        assert exact_jaccard(set(), set()) == 1.0
        assert exact_jaccard(set(), {"a"}) == 0.0
        assert exact_jaccard({"a"}, set()) == 0.0

    def test_identical_and_disjoint(self) -> None:
        s = {"a", "b", "c"}
        assert exact_jaccard(s, s) == 1.0
        assert exact_jaccard({"a", "b"}, {"c", "d"}) == 0.0

    def test_partial_overlap(self) -> None:
        assert exact_jaccard({"a", "b", "c"}, {"b", "c", "d"}) == pytest.approx(0.5)

    @given(
        a=st.sets(st.text(max_size=10), max_size=30),
        b=st.sets(st.text(max_size=10), max_size=30),
    )
    def test_symmetry_and_bounds(self, a: set[str], b: set[str]) -> None:
        jab = exact_jaccard(a, b)
        jba = exact_jaccard(b, a)
        assert 0.0 <= jab <= 1.0
        assert jab == jba
        assert exact_jaccard(a, a) == 1.0


class TestMinHash:
    """Tests for minhash and estimate_jaccard."""

    def test_empty_set_consistency(self) -> None:
        sig_empty_1 = minhash(set(), num_hashes=64, seed=42)
        sig_empty_2 = minhash(set(), num_hashes=64, seed=42)
        sig_non_empty = minhash({"abc"}, num_hashes=64, seed=42)

        assert sig_empty_1 == [EMPTY_SIGNATURE_VALUE] * 64
        assert estimate_jaccard(sig_empty_1, sig_empty_2) == 1.0
        assert estimate_jaccard(sig_empty_1, sig_non_empty) == 0.0

    def test_deterministic_with_fixed_seed(self) -> None:
        shingles = character_shingles("RouteOpt duplicate detection system", k=3)
        sig_1 = minhash(shingles, num_hashes=128, seed=123)
        sig_2 = minhash(shingles, num_hashes=128, seed=123)
        sig_other = minhash(shingles, num_hashes=128, seed=999)

        assert sig_1 == sig_2
        assert sig_1 != sig_other
        assert len(sig_1) == 128
        assert all(0 <= v < MERSENNE_PRIME for v in sig_1)

    def test_identical_documents_have_similarity_one(self) -> None:
        s = character_shingles("phát hiện tài liệu trùng lặp tiếng việt", k=3)
        sig = minhash(s, num_hashes=128, seed=42)
        assert estimate_jaccard(sig, sig) == 1.0

    def test_estimation_accuracy_on_known_overlap(self) -> None:
        set_a = {f"shingle_{i}" for i in range(100)}
        set_b = {f"shingle_{i}" for i in range(40, 140)}
        true_j = exact_jaccard(set_a, set_b)  # 60 / 140 ≈ 0.4286

        sig_a = minhash(set_a, num_hashes=512, seed=42)
        sig_b = minhash(set_b, num_hashes=512, seed=42)
        est_j = estimate_jaccard(sig_a, sig_b)

        # Standard error with m=512 is <= 1/(2*sqrt(512)) ≈ 0.0221.
        assert abs(est_j - true_j) < 0.08

    def test_disjoint_sets_low_estimate(self) -> None:
        set_a = {f"a_{i}" for i in range(50)}
        set_b = {f"b_{i}" for i in range(50)}
        sig_a = minhash(set_a, num_hashes=128, seed=42)
        sig_b = minhash(set_b, num_hashes=128, seed=42)
        assert estimate_jaccard(sig_a, sig_b) < 0.05

    def test_invalid_parameters(self) -> None:
        with pytest.raises(ValueError, match="positive integer"):
            minhash({"a"}, num_hashes=0)
        with pytest.raises(ValueError, match="positive integer"):
            generate_hash_coefficients(num_hashes=-3)
        with pytest.raises(ValueError, match="non-empty"):
            estimate_jaccard([], [])
        with pytest.raises(ValueError, match="lengths must match"):
            estimate_jaccard([1, 2], [1, 2, 3])
