"""Unit and property-based tests for src.algorithms.jaro_winkler."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from src.algorithms.jaro_winkler import jaro_similarity, jaro_winkler


class TestJaroSimilarity:
    """Tests for jaro_similarity."""

    def test_empty_and_identical(self) -> None:
        assert jaro_similarity("", "") == 1.0
        assert jaro_similarity("", "abc") == 0.0
        assert jaro_similarity("abc", "") == 0.0
        assert jaro_similarity("hello", "hello") == 1.0

    def test_no_matches(self) -> None:
        assert jaro_similarity("abc", "xyz") == 0.0

    @pytest.mark.parametrize(
        ("a", "b", "expected"),
        [
            # Classic Winkler/Jaro reference pairs
            ("MARTHA", "MARHTA", 0.944444),
            ("DWAYNE", "DUANE", 0.822222),
            ("DIXON", "DICKSONX", 0.766667),
            ("CRATE", "TRACE", 0.733333),
        ],
    )
    def test_known_reference_examples(
        self, a: str, b: str, expected: float
    ) -> None:
        assert jaro_similarity(a, b) == pytest.approx(expected, abs=1e-5)
        assert jaro_similarity(b, a) == pytest.approx(expected, abs=1e-5)


class TestJaroWinkler:
    """Tests for jaro_winkler."""

    def test_empty_and_identical(self) -> None:
        assert jaro_winkler("", "") == 1.0
        assert jaro_winkler("", "abc") == 0.0
        assert jaro_winkler("abc", "") == 0.0
        assert jaro_winkler("dupdetect", "dupdetect") == 1.0

    def test_no_matches_returns_zero(self) -> None:
        assert jaro_winkler("abc", "xyz") == 0.0

    @pytest.mark.parametrize(
        ("a", "b", "expected"),
        [
            # Classic Jaro-Winkler reference values (p=0.1, max_prefix=4)
            ("MARTHA", "MARHTA", 0.961111),
            ("DWAYNE", "DUANE", 0.840000),
            ("DIXON", "DICKSONX", 0.813333),
        ],
    )
    def test_known_reference_examples(
        self, a: str, b: str, expected: float
    ) -> None:
        assert jaro_winkler(a, b) == pytest.approx(expected, abs=1e-5)

    def test_max_prefix_zero_equals_jaro(self) -> None:
        assert jaro_winkler("MARTHA", "MARHTA", prefix_scale=0.0, max_prefix=0) == (
            jaro_similarity("MARTHA", "MARHTA")
        )

    def test_prefix_boost_capped_at_max_prefix(self) -> None:
        # Both share 6-char prefix "ABCDEF", but max_prefix=4 caps the boost.
        a = "ABCDEFGH"
        b = "ABCDEFXY"
        j = jaro_similarity(a, b)
        expected = j + 4 * 0.1 * (1.0 - j)
        assert jaro_winkler(a, b, prefix_scale=0.1, max_prefix=4) == pytest.approx(
            expected
        )

    def test_unicode_and_vietnamese(self) -> None:
        assert jaro_winkler("Nguyễn Văn An", "Nguyễn Văn Anh") > 0.95
        assert jaro_winkler("Hà Nội", "Hải Phòng") < jaro_winkler("Hà Nội", "Hà Nam")

    def test_invalid_parameters_raise(self) -> None:
        with pytest.raises(ValueError, match="max_prefix must be non-negative"):
            jaro_winkler("a", "b", max_prefix=-1)
        with pytest.raises(ValueError, match="prefix_scale must be in"):
            jaro_winkler("a", "b", prefix_scale=-0.1, max_prefix=4)
        with pytest.raises(ValueError, match="prefix_scale must be in"):
            jaro_winkler("a", "b", prefix_scale=0.3, max_prefix=4)

    @given(a=st.text(max_size=25), b=st.text(max_size=25))
    def test_bounds_and_symmetry(self, a: str, b: str) -> None:
        score_ab = jaro_winkler(a, b)
        assert 0.0 <= score_ab <= 1.0
        assert score_ab == pytest.approx(jaro_winkler(b, a))
        assert score_ab >= jaro_similarity(a, b) - 1e-12
