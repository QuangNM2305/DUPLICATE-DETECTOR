"""Unit and property-based tests for src.algorithms.shingling."""

from __future__ import annotations

import unicodedata

import pytest
from hypothesis import given
from hypothesis import strategies as st

from src.algorithms.shingling import character_shingles, word_shingles


class TestCharacterShingles:
    """Tests for character_shingles."""

    def test_empty_and_whitespace(self) -> None:
        assert character_shingles("") == set()
        assert character_shingles("   \t\n  ") == set()

    def test_short_string(self) -> None:
        assert character_shingles("ab", k=3) == {"ab"}
        assert character_shingles("abc", k=3) == {"abc"}

    def test_standard_trigrams(self) -> None:
        assert character_shingles("abcd", k=3) == {"abc", "bcd"}
        assert character_shingles("aaaa", k=2) == {"aa"}

    def test_normalization_and_whitespace_collapse(self) -> None:
        assert character_shingles("  Hello   WORLD  ", k=3) == character_shingles(
            "hello world", k=3
        )

    def test_vietnamese_unicode_nfc_nfd_equivalence(self) -> None:
        nfc = unicodedata.normalize("NFC", "Tiếng Việt Nam")
        nfd = unicodedata.normalize("NFD", "Tiếng Việt Nam")
        assert character_shingles(nfc, k=3) == character_shingles(nfd, k=3)
        assert "tiế" in character_shingles(nfc, k=3)

    @pytest.mark.parametrize("bad_k", [0, -1, -10])
    def test_invalid_k_raises(self, bad_k: int) -> None:
        with pytest.raises(ValueError, match="positive integer"):
            character_shingles("hello", k=bad_k)

    @given(text=st.text(max_size=100), k=st.integers(min_value=1, max_value=10))
    def test_shingles_property_length_bound(self, text: str, k: int) -> None:
        result = character_shingles(text, k=k)
        assert isinstance(result, set)
        for s in result:
            assert 1 <= len(s) <= k


class TestWordShingles:
    """Tests for word_shingles."""

    def test_empty_and_punctuation_only(self) -> None:
        assert word_shingles("") == set()
        assert word_shingles("   ") == set()
        assert word_shingles("... !!! ---") == set()

    def test_fewer_words_than_k(self) -> None:
        assert word_shingles("Hello", k=2) == {"hello"}
        assert word_shingles("Hello world", k=3) == {"hello world"}

    def test_standard_bigrams(self) -> None:
        assert word_shingles("the quick brown fox", k=2) == {
            "the quick",
            "quick brown",
            "brown fox",
        }

    def test_punctuation_ignored_between_words(self) -> None:
        assert word_shingles("Việt Nam, tươi đẹp.", k=2) == word_shingles(
            "việt nam tươi đẹp", k=2
        )

    def test_vietnamese_unicode_nfc_nfd_equivalence(self) -> None:
        nfc = unicodedata.normalize("NFC", "Đại học Quốc gia Hà Nội")
        nfd = unicodedata.normalize("NFD", "Đại học Quốc gia Hà Nội")
        assert word_shingles(nfc, k=2) == word_shingles(nfd, k=2)
        assert "đại học" in word_shingles(nfc, k=2)

    @pytest.mark.parametrize("bad_k", [0, -1, -5])
    def test_invalid_k_raises(self, bad_k: int) -> None:
        with pytest.raises(ValueError, match="positive integer"):
            word_shingles("one two", k=bad_k)

    @given(text=st.text(max_size=100), k=st.integers(min_value=1, max_value=5))
    def test_word_shingles_property(self, text: str, k: int) -> None:
        result = word_shingles(text, k=k)
        assert isinstance(result, set)
        for s in result:
            assert 1 <= len(s.split(" ")) <= k
