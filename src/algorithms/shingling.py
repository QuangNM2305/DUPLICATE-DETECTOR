"""Text shingling utilities for duplicate detection.

Supports character n-grams and word n-grams with Unicode NFC normalization
(including Vietnamese diacritics) and consistent empty/short-string handling.
"""

from __future__ import annotations

import re
import unicodedata

_WHITESPACE_RE = re.compile(r"\s+")
_WORD_RE = re.compile(r"\w+", flags=re.UNICODE)


def _normalize_text(text: str) -> str:
    """Normalize Unicode to NFC, lowercase, and collapse whitespace."""
    normalized = unicodedata.normalize("NFC", text).lower()
    return _WHITESPACE_RE.sub(" ", normalized).strip()


def character_shingles(text: str, k: int = 3) -> set[str]:
    """Generate the set of character k-shingles (n-grams) for ``text``.

    Args:
        text: Input string (supports full Unicode and Vietnamese text).
        k: Shingle length in characters. Must be a positive integer.

    Returns:
        A set of unique character k-grams. For empty or whitespace-only
        strings, returns an empty set. For non-empty strings shorter than
        ``k`` characters after normalization, returns a singleton set
        containing the normalized string.

    Raises:
        ValueError: If ``k < 1``.

    Complexity:
        Time: O(n * k), Space: O(n * k), where n = len(text).
    """
    if k < 1:
        raise ValueError(f"k must be a positive integer, got {k}")

    normalized = _normalize_text(text)
    if not normalized:
        return set()

    if len(normalized) <= k:
        return {normalized}

    return {normalized[i : i + k] for i in range(len(normalized) - k + 1)}


def word_shingles(text: str, k: int = 2) -> set[str]:
    """Generate the set of word k-shingles (n-grams) for ``text``.

    Tokens are extracted using Unicode-aware word boundaries after NFC
    normalization and lowercasing, so Vietnamese diacritics and composed vs.
    decomposed encodings are handled consistently.

    Args:
        text: Input string (supports full Unicode and Vietnamese text).
        k: Number of consecutive words per shingle. Must be a positive integer.

    Returns:
        A set of unique space-joined word k-grams. For empty text or text
        without word tokens, returns an empty set. For text with fewer than
        ``k`` words, returns a singleton set containing the joined words.

    Raises:
        ValueError: If ``k < 1``.

    Complexity:
        Time: O(n + w * k), Space: O(w * k), where n = len(text) and w is
        the number of word tokens.
    """
    if k < 1:
        raise ValueError(f"k must be a positive integer, got {k}")

    normalized = _normalize_text(text)
    if not normalized:
        return set()

    words = _WORD_RE.findall(normalized)
    if not words:
        return set()

    if len(words) <= k:
        return {" ".join(words)}

    return {" ".join(words[i : i + k]) for i in range(len(words) - k + 1)}
