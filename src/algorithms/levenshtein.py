"""Levenshtein edit distance using memory-efficient rolling-row DP.

Computes the minimum number of single-character insertions, deletions, and
substitutions required to transform string ``a`` into string ``b``.

Complexity:
    Time: O(m * n), where m = len(a) and n = len(b).
    Space: O(min(m, n)) using two rolling rows (swapping so the shorter
    string defines the row width).
"""

from __future__ import annotations


def levenshtein(a: str, b: str) -> int:
    """Compute the exact Levenshtein edit distance between ``a`` and ``b``.

    Supports arbitrary Unicode strings (including Vietnamese diacritics) by
    operating on Python code points.

    Args:
        a: First string.
        b: Second string.

    Returns:
        Non-negative integer edit distance.
    """
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)

    # Ensure ``b`` is the shorter string so auxiliary space is O(min(m, n)).
    if len(a) < len(b):
        a, b = b, a

    n = len(b)
    prev_row = list(range(n + 1))

    for i, char_a in enumerate(a, start=1):
        curr_row = [i] + [0] * n
        for j, char_b in enumerate(b, start=1):
            cost = 0 if char_a == char_b else 1
            curr_row[j] = min(
                prev_row[j] + 1,       # deletion
                curr_row[j - 1] + 1,   # insertion
                prev_row[j - 1] + cost,  # substitution / match
            )
        prev_row = curr_row

    return prev_row[n]


def normalized_levenshtein(a: str, b: str) -> float:
    """Compute normalized Levenshtein similarity in ``[0.0, 1.0]``.

    Defined as:

        1.0 - levenshtein(a, b) / max(len(a), len(b))

    When both strings are empty, returns ``1.0`` (identical empty strings).

    Args:
        a: First string.
        b: Second string.

    Returns:
        Similarity score in ``[0.0, 1.0]``.
    """
    max_len = max(len(a), len(b))
    if max_len == 0:
        return 1.0

    distance = levenshtein(a, b)
    return 1.0 - (distance / max_len)
