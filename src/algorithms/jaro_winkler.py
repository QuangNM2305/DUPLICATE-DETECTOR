"""Jaro and Jaro-Winkler string similarity algorithms.

Mathematical Definition:
    Let s1 and s2 be strings of lengths n1 and n2. Two characters s1[i] and
    s2[j] are considered matching if s1[i] == s2[j] and

        |i - j| <= max(n1, n2) // 2 - 1

    Let m be the number of matched characters and t be half the number of
    transpositions (matched characters appearing in different relative order).
    The Jaro similarity is:

        J(s1, s2) = 0                                        if m == 0
                  = (1 / 3) * (m/n1 + m/n2 + (m - t)/m)      otherwise

    The Jaro-Winkler similarity boosts strings sharing a common prefix of
    length l (capped at max_prefix, standard 4) with scaling factor p
    (standard 0.1, constrained so p * max_prefix <= 1.0):

        JW(s1, s2) = J(s1, s2) + l * p * (1 - J(s1, s2))

Complexity:
    Time: O(n1 * n2) worst case (bounded by matching window).
    Space: O(n1 + n2) for match flag arrays.
"""

from __future__ import annotations


def jaro_similarity(a: str, b: str) -> float:
    """Compute the Jaro similarity between ``a`` and ``b`` in ``[0.0, 1.0]``.

    Args:
        a: First string.
        b: Second string.

    Returns:
        Jaro similarity score in ``[0.0, 1.0]``. Returns ``1.0`` if both
        strings are empty, and ``0.0`` if exactly one is empty or there are
        no matching characters.
    """
    if a == b:
        return 1.0
    len_a = len(a)
    len_b = len(b)
    if len_a == 0 or len_b == 0:
        return 0.0

    match_window = max(0, max(len_a, len_b) // 2 - 1)
    a_matches = [False] * len_a
    b_matches = [False] * len_b

    matches = 0
    for i in range(len_a):
        start = max(0, i - match_window)
        end = min(len_b, i + match_window + 1)
        char_a = a[i]
        for j in range(start, end):
            if not b_matches[j] and char_a == b[j]:
                a_matches[i] = True
                b_matches[j] = True
                matches += 1
                break

    if matches == 0:
        return 0.0

    transpositions = 0
    k = 0
    for i in range(len_a):
        if not a_matches[i]:
            continue
        while not b_matches[k]:
            k += 1
        if a[i] != b[k]:
            transpositions += 1
        k += 1

    half_transpositions = transpositions / 2.0
    return (
        (matches / len_a)
        + (matches / len_b)
        + ((matches - half_transpositions) / matches)
    ) / 3.0


def jaro_winkler(
    a: str,
    b: str,
    prefix_scale: float = 0.1,
    max_prefix: int = 4,
) -> float:
    """Compute the Jaro-Winkler similarity between ``a`` and ``b``.

    Args:
        a: First string.
        b: Second string.
        prefix_scale: Winkler prefix scaling factor ``p`` (default ``0.1``).
            Must satisfy ``0.0 <= prefix_scale <= 1.0 / max_prefix`` (when
            ``max_prefix > 0``) so the score stays bounded in ``[0.0, 1.0]``.
        max_prefix: Maximum common prefix length considered (default ``4``).
            Must be non-negative.

    Returns:
        Jaro-Winkler similarity score in ``[0.0, 1.0]``.

    Raises:
        ValueError: If ``max_prefix < 0`` or ``prefix_scale`` is out of range.
    """
    if max_prefix < 0:
        raise ValueError(f"max_prefix must be non-negative, got {max_prefix}")
    if prefix_scale < 0.0 or (
        max_prefix > 0 and prefix_scale > 1.0 / max_prefix
    ):
        raise ValueError(
            f"prefix_scale must be in [0.0, {1.0 / max_prefix if max_prefix > 0 else 0.0}], "
            f"got {prefix_scale}"
        )

    jaro = jaro_similarity(a, b)
    if jaro == 0.0 or jaro == 1.0 or max_prefix == 0:
        return jaro

    prefix_limit = min(max_prefix, len(a), len(b))
    prefix_len = 0
    for i in range(prefix_limit):
        if a[i] == b[i]:
            prefix_len += 1
        else:
            break

    return jaro + prefix_len * prefix_scale * (1.0 - jaro)
