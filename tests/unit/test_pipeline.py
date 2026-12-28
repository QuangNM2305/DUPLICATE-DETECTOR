"""Unit tests for src.algorithms.similarity and src.algorithms.pipeline."""

from __future__ import annotations

import pytest

from src.algorithms.pipeline import (
    detect_duplicates,
    detect_duplicates_brute_force,
    detect_structured_duplicates,
)
from src.algorithms.similarity import (
    compute_group_similarity,
    compute_text_similarity,
    verify_candidate_pairs,
)


class TestSimilarityHelpers:
    """Tests for src.algorithms.similarity."""

    def test_supported_methods(self) -> None:
        assert (
            compute_text_similarity(
                "hello world", "hello world", method="jaccard"
            )
            == 1.0
        )
        assert (
            compute_text_similarity(
                "hello world foo", "hello world foo", method="word_jaccard", k=2
            )
            == 1.0
        )
        assert compute_text_similarity("kitten", "sitting", method="levenshtein") == pytest.approx(
            4.0 / 7.0
        )
        assert compute_text_similarity("MARTHA", "MARHTA", method="jaro_winkler") == pytest.approx(
            0.961111, abs=1e-5
        )

    def test_invalid_method_and_threshold_raise(self) -> None:
        with pytest.raises(ValueError, match="unsupported similarity method"):
            compute_text_similarity("a", "b", method="unknown")
        with pytest.raises(ValueError, match="threshold must be in"):
            verify_candidate_pairs(["a", "b"], {(0, 1)}, threshold=1.5)
        with pytest.raises(ValueError, match="unsupported similarity method"):
            verify_candidate_pairs(["a", "b"], {(0, 1)}, method="bad_method")

    def test_verify_candidate_pairs_filters_by_threshold(self) -> None:
        items = ["MARTHA", "MARHTA", "ZZZZZZ"]
        verified = verify_candidate_pairs(
            items, {(0, 1), (0, 2)}, threshold=0.9, method="jaro_winkler"
        )
        assert list(verified.keys()) == [(0, 1)]
        assert verified[(0, 1)] > 0.9

    def test_compute_group_similarity_empty(self) -> None:
        assert compute_group_similarity([0, 1], {}) == 0.0
        assert compute_group_similarity([0, 1], {(2, 3): 0.9}) == 0.0
        assert compute_group_similarity([0, 1, 2], {(0, 1): 0.8, (1, 2): 0.9}) == 0.85


class TestTextPipeline:
    """Tests for detect_duplicates and detect_duplicates_brute_force."""

    @pytest.mark.parametrize("records", [[], ["only one document"]])
    def test_empty_and_single_record(self, records: list[str]) -> None:
        expected = {
            "duplicate_groups": [],
            "total_records": len(records),
            "duplicate_count": 0,
            "candidate_pairs": 0,
        }
        assert detect_duplicates(records) == expected
        assert detect_duplicates_brute_force(records) == expected

    def test_invalid_threshold_raises(self) -> None:
        with pytest.raises(ValueError, match="threshold must be in"):
            detect_duplicates(["a", "b"], threshold=-0.1)
        with pytest.raises(ValueError, match="threshold must be in"):
            detect_duplicates_brute_force(["a", "b"], threshold=1.2)

    def test_all_unique_documents(self) -> None:
        docs = [
            "astronomy stars telescope galaxy nebula planet",
            "cooking recipe pho noodle soup traditional hanoi",
            "football match championship stadium goal referee",
        ]
        result = detect_duplicates(docs, threshold=0.8)
        bf_result = detect_duplicates_brute_force(docs, threshold=0.8)

        assert result["duplicate_groups"] == []
        assert result["total_records"] == 3
        assert result["duplicate_count"] == 0
        assert bf_result["duplicate_groups"] == []
        assert bf_result["candidate_pairs"] == 3

    def test_transitive_duplicate_group_matches_brute_force(self) -> None:
        docs = [
            "hệ thống phát hiện tài liệu trùng lặp sử dụng thuật toán minhash và lsh",
            "hệ thống phát hiện tài liệu trùng lặp sử dụng thuật toán minhash và lsh!",
            "hệ thống phát hiện tài liệu trùng lặp sử dụng thuật toán minhash và lsh!!",
            "bài viết hoàn toàn khác về thời tiết nhiệt đới gió mùa ở miền bắc",
        ]
        result = detect_duplicates(docs, threshold=0.8, num_hashes=128, bands=16, seed=42)
        bf_result = detect_duplicates_brute_force(docs, threshold=0.8)

        assert result["total_records"] == 4
        assert result["duplicate_count"] == 3
        assert len(result["duplicate_groups"]) == 1
        assert result["duplicate_groups"][0]["group_id"] == 1
        assert result["duplicate_groups"][0]["records"] == [0, 1, 2]
        assert result["duplicate_groups"][0]["similarity"] >= 0.8

        # Matches brute-force exact ground truth on this dataset.
        assert result["duplicate_groups"] == bf_result["duplicate_groups"]
        assert result["duplicate_count"] == bf_result["duplicate_count"]
        assert bf_result["candidate_pairs"] == 6

    def test_deterministic_with_fixed_seed(self) -> None:
        docs = [
            "routeopt duplicate detection core algorithm module",
            "routeopt duplicate detection core algorithm module v2",
            "unrelated finance quarterly balance sheet report",
        ]
        r1 = detect_duplicates(docs, threshold=0.7, num_hashes=128, bands=16, seed=7)
        r2 = detect_duplicates(docs, threshold=0.7, num_hashes=128, bands=16, seed=7)
        assert r1 == r2


class TestStructuredPipeline:
    """Tests for detect_structured_duplicates."""

    def test_empty_and_single_record(self) -> None:
        assert detect_structured_duplicates([], "city", "name") == {
            "duplicate_groups": [],
            "total_records": 0,
            "duplicate_count": 0,
            "candidate_pairs": 0,
        }
        assert detect_structured_duplicates([{"city": "HN", "name": "An"}], "city", "name") == {
            "duplicate_groups": [],
            "total_records": 1,
            "duplicate_count": 0,
            "candidate_pairs": 0,
        }

    def test_invalid_threshold_raises(self) -> None:
        with pytest.raises(ValueError, match="threshold must be in"):
            detect_structured_duplicates(
                [{"city": "HN", "name": "An"}, {"city": "HN", "name": "An"}],
                "city",
                "name",
                threshold=2.0,
            )

    def test_exact_blocking_with_jaro_winkler(self) -> None:
        records = [
            {"city": "Hanoi", "name": "Nguyễn Văn An"},
            {"city": "hanoi", "name": "Nguyễn Văn Anh"},
            {"city": "HCMC", "name": "Nguyễn Văn An"},  # different block
            {"city": "Hanoi", "name": "Trần Thị Bình"},
        ]
        result = detect_structured_duplicates(
            records,
            blocking_key="city",
            compare_field="name",
            threshold=0.9,
            method="jaro_winkler",
        )
        assert result["total_records"] == 4
        assert result["duplicate_count"] == 2
        assert result["candidate_pairs"] == 3  # only within Hanoi block
        assert result["duplicate_groups"][0]["records"] == [0, 1]
        assert result["duplicate_groups"][0]["similarity"] > 0.9

    def test_sorted_neighborhood_blocking_with_levenshtein(self) -> None:
        records = [
            {"code": "HN-001", "name": "Công ty TNHH ABC"},
            {"code": "HN-002", "name": "Công ty TNHH ABD"},
            {"code": "SG-999", "name": "Quán Phở Gia Truyền"},
        ]
        result = detect_structured_duplicates(
            records,
            blocking_key="code",
            compare_field="name",
            threshold=0.9,
            method="levenshtein",
            window_size=2,
        )
        assert result["total_records"] == 3
        assert result["candidate_pairs"] == 2
        assert result["duplicate_count"] == 2
        assert result["duplicate_groups"][0]["records"] == [0, 1]
