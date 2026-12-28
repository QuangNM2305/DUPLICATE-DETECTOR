"""Unit tests for src.algorithms.blocking."""

from __future__ import annotations

import pytest

from src.algorithms.blocking import (
    exact_blocking,
    generate_blocking_pairs,
    key_based_blocking,
    sorted_neighborhood_blocking,
)


class TestExactBlocking:
    """Tests for exact_blocking and generate_blocking_pairs."""

    def test_empty_records(self) -> None:
        assert exact_blocking([], "city") == {}
        assert generate_blocking_pairs([], "city") == set()

    def test_groups_by_normalized_key_and_skips_missing(self) -> None:
        records = [
            {"id": 0, "city": "Hanoi"},
            {"id": 1, "city": "  hanoi  "},
            {"id": 2, "city": "Danang"},
            {"id": 3},  # missing field
            {"id": 4, "city": None},  # None value
            {"id": 5, "city": "   "},  # whitespace-only value
            {"id": 6, "city": "HANOI"},
        ]
        blocks = exact_blocking(records, "city")
        assert blocks == {"hanoi": [0, 1, 6], "danang": [2]}

    def test_generate_blocking_pairs_canonical(self) -> None:
        records = [
            {"name": "An", "city": "Hanoi"},
            {"name": "An Nguyen", "city": "hanoi"},
            {"name": "Binh", "city": "HCMC"},
            {"name": "An N.", "city": "HANOI"},
        ]
        pairs = generate_blocking_pairs(records, "city")
        assert pairs == {(0, 1), (0, 3), (1, 3)}
        for i, j in pairs:
            assert i < j

    def test_no_pairs_when_all_unique(self) -> None:
        records = [{"city": "A"}, {"city": "B"}, {"city": "C"}]
        assert generate_blocking_pairs(records, "city") == set()


class TestKeyBasedBlocking:
    """Tests for key_based_blocking."""

    def test_custom_prefix_key_fn(self) -> None:
        records = [
            {"name": "Nguyễn Văn An"},
            {"name": "Nguyễn Thị Bình"},
            {"name": "Trần Minh Quang"},
            {"name": ""},
            {},
        ]

        def first_word_key(rec: dict[str, str]) -> str | None:
            name = rec.get("name")
            if not name:
                return None
            return name.split()[0]

        blocks = key_based_blocking(records, first_word_key)
        assert blocks == {"nguyễn": [0, 1], "trần": [2]}


class TestSortedNeighborhoodBlocking:
    """Tests for sorted_neighborhood_blocking."""

    def test_empty_single_and_window_one(self) -> None:
        assert sorted_neighborhood_blocking([], "name", window_size=3) == set()
        assert (
            sorted_neighborhood_blocking([{"name": "a"}], "name", window_size=3)
            == set()
        )
        assert (
            sorted_neighborhood_blocking(
                [{"name": "a"}, {"name": "b"}], "name", window_size=1
            )
            == set()
        )

    def test_catches_near_keys_and_skips_missing(self) -> None:
        records = [
            {"name": "charlie"},
            {},  # missing key
            {"name": "alpha"},
            {"name": None},  # None key
            {"name": "alphb"},
            {"name": "delta"},
        ]
        # Sorted order of valid keys: alpha (2), alphb (4), charlie (0), delta (5)
        pairs = sorted_neighborhood_blocking(records, "name", window_size=2)
        assert pairs == {(2, 4), (0, 4), (0, 5)}

    def test_window_three_generates_wider_neighborhood(self) -> None:
        records = [
            {"key": "a"},
            {"key": "b"},
            {"key": "c"},
            {"key": "d"},
        ]
        pairs = sorted_neighborhood_blocking(records, "key", window_size=3)
        assert pairs == {(0, 1), (0, 2), (1, 2), (1, 3), (2, 3)}

    @pytest.mark.parametrize("bad_window", [0, -1, -5])
    def test_invalid_window_size_raises(self, bad_window: int) -> None:
        with pytest.raises(ValueError, match="positive integer"):
            sorted_neighborhood_blocking([{"key": "a"}], "key", window_size=bad_window)
