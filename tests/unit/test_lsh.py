"""Unit tests for src.algorithms.lsh."""

from __future__ import annotations

import pytest

from src.algorithms.lsh import approximate_threshold, candidate_probability, lsh
from src.algorithms.minhash import exact_jaccard, minhash
from src.algorithms.shingling import character_shingles


class TestLSHProbability:
    """Tests for candidate_probability and approximate_threshold."""

    def test_boundary_values(self) -> None:
        assert candidate_probability(0.0, bands=16, rows=8) == 0.0
        assert candidate_probability(1.0, bands=16, rows=8) == 1.0

    def test_monotonic_in_similarity(self) -> None:
        probs = [candidate_probability(s, bands=16, rows=8) for s in [0.1, 0.4, 0.7, 0.9]]
        assert probs == sorted(probs)

    def test_more_bands_increases_candidate_probability(self) -> None:
        # For fixed m = 128: (b=32, r=4) vs (b=16, r=8)
        p_more_bands = candidate_probability(0.5, bands=32, rows=4)
        p_fewer_bands = candidate_probability(0.5, bands=16, rows=8)
        assert p_more_bands > p_fewer_bands

    def test_approximate_threshold(self) -> None:
        t = approximate_threshold(bands=16, rows=8)
        assert 0.5 < t < 0.85
        assert approximate_threshold(bands=32, rows=4) < approximate_threshold(
            bands=16, rows=8
        )

    def test_invalid_probability_params(self) -> None:
        with pytest.raises(ValueError, match="\\[0.0, 1.0\\]"):
            candidate_probability(-0.1, bands=16, rows=8)
        with pytest.raises(ValueError, match="\\[0.0, 1.0\\]"):
            candidate_probability(1.1, bands=16, rows=8)
        with pytest.raises(ValueError, match="bands must be a positive integer"):
            candidate_probability(0.5, bands=0, rows=8)
        with pytest.raises(ValueError, match="rows must be a positive integer"):
            candidate_probability(0.5, bands=16, rows=0)
        with pytest.raises(ValueError, match="bands must be a positive integer"):
            approximate_threshold(bands=0, rows=8)
        with pytest.raises(ValueError, match="rows must be a positive integer"):
            approximate_threshold(bands=16, rows=0)


class TestLSH:
    """Tests for banding-based LSH candidate generation."""

    def test_empty_and_single_signature(self) -> None:
        assert lsh([], bands=16) == set()
        sig = minhash(character_shingles("hello world"), num_hashes=128, seed=42)
        assert lsh([sig], bands=16) == set()

    def test_identical_signatures_always_candidate(self) -> None:
        sig = minhash(character_shingles("duplicate document text"), num_hashes=128, seed=42)
        candidates = lsh([sig, sig, sig], bands=16)
        assert candidates == {(0, 1), (0, 2), (1, 2)}

    def test_canonical_no_duplicates_no_self_pairs(self) -> None:
        docs = [
            "the quick brown fox jumps over the lazy dog",
            "the quick brown fox jumps over a lazy dog",
            "completely unrelated astronomy galaxy telescope nebula",
        ]
        sigs = [minhash(character_shingles(d, k=3), num_hashes=128, seed=42) for d in docs]
        candidates = lsh(sigs, bands=16)

        for i, j in candidates:
            assert i < j
        assert (0, 1) in candidates

    def test_recall_against_brute_force_on_near_duplicates(self) -> None:
        docs = [
            "hệ thống phát hiện tài liệu trùng lặp sử dụng thuật toán minhash và lsh",
            "hệ thống phát hiện tài liệu trùng lặp sử dụng thuật toán minhash và lsh!",
            "bài viết hoàn toàn khác về thời tiết nhiệt đới gió mùa ở miền bắc",
            "công thức nấu ăn phở bò hà nội truyền thống với nước dùng đậm đà",
            "chương trình học toán rời rạc và lý thuyết đồ thị cơ bản cho sinh viên",
        ]
        shingle_sets = [character_shingles(d, k=3) for d in docs]
        sigs = [minhash(s, num_hashes=128, seed=42) for s in shingle_sets]

        threshold = 0.8
        brute_force_pairs = {
            (i, j)
            for i in range(len(docs))
            for j in range(i + 1, len(docs))
            if exact_jaccard(shingle_sets[i], shingle_sets[j]) >= threshold
        }
        candidates = lsh(sigs, bands=16)

        assert brute_force_pairs == {(0, 1)}
        assert brute_force_pairs.issubset(candidates)

    def test_invalid_inputs_raise(self) -> None:
        with pytest.raises(ValueError, match="positive integer"):
            lsh([[1, 2, 3, 4]], bands=0)
        with pytest.raises(ValueError, match="non-empty"):
            lsh([[]], bands=1)
        with pytest.raises(ValueError, match="inconsistent signature length"):
            lsh([[1, 2, 3, 4], [1, 2]], bands=2)
        with pytest.raises(ValueError, match="divisible"):
            lsh([[1, 2, 3, 4, 5]], bands=2)
