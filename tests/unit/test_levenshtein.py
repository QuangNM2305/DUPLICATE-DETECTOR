"""Unit and property-based tests for src.algorithms.levenshtein."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from src.algorithms.levenshtein import levenshtein, normalized_levenshtein


class TestLevenshtein:
    """Tests for levenshtein edit distance."""

    def test_empty_strings(self) -> None:
        assert levenshtein("", "") == 0
        assert levenshtein("", "abc") == 3
        assert levenshtein("hello", "") == 5

    def test_identical_strings(self) -> None:
        assert levenshtein("dupdetect", "dupdetect") == 0
        assert levenshtein("Việt Nam", "Việt Nam") == 0

    @pytest.mark.parametrize(
        ("a", "b", "expected"),
        [
            ("kitten", "sitting", 3),
            ("saturday", "sunday", 3),
            ("flaw", "lawn", 2),
            ("book", "back", 2),
            ("a", "b", 1),
            ("ab", "ba", 2),  # two edits (no transposition op in Levenshtein)
            ("abc", "abxc", 1),  # single insertion
            ("abxc", "abc", 1),  # single deletion
        ],
    )
    def test_known_reference_pairs(self, a: str, b: str, expected: int) -> None:
        assert levenshtein(a, b) == expected
        # Test swapped branch where len(a) < len(b)
        assert levenshtein(b, a) == expected

    def test_unicode_and_vietnamese(self) -> None:
        assert levenshtein("hà nội", "ha noi") == 2
        assert levenshtein("phở", "phổ") == 1
        assert levenshtein("cà phê", "cà phê") == 0

    @given(a=st.text(max_size=25), b=st.text(max_size=25))
    def test_metric_properties(self, a: str, b: str) -> None:
        d_ab = levenshtein(a, b)
        assert d_ab == levenshtein(b, a)  # symmetry
        assert d_ab >= 0  # non-negativity
        assert d_ab <= max(len(a), len(b))  # upper bound
        assert d_ab >= abs(len(a) - len(b))  # lower bound


class TestNormalizedLevenshtein:
    """Tests for normalized_levenshtein similarity."""

    def test_empty_strings(self) -> None:
        assert normalized_levenshtein("", "") == 1.0
        assert normalized_levenshtein("", "abc") == 0.0
        assert normalized_levenshtein("abc", "") == 0.0

    def test_identical_and_disjoint(self) -> None:
        assert normalized_levenshtein("algorithm", "algorithm") == 1.0
        assert normalized_levenshtein("abc", "xyz") == 0.0

    def test_known_value(self) -> None:
        # kitten -> sitting: distance 3, max len 7 -> 1 - 3/7 = 4/7
        assert normalized_levenshtein("kitten", "sitting") == pytest.approx(4.0 / 7.0)

    @given(a=st.text(max_size=25), b=st.text(max_size=25))
    def test_bounds_and_symmetry(self, a: str, b: str) -> None:
        s_ab = normalized_levenshtein(a, b)
        assert 0.0 <= s_ab <= 1.0
        assert s_ab == pytest.approx(normalized_levenshtein(b, a))
