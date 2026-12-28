"""Unified similarity scoring and candidate pair verification helpers."""

from __future__ import annotations

from src.algorithms.jaro_winkler import jaro_winkler
from src.algorithms.levenshtein import normalized_levenshtein
from src.algorithms.minhash import exact_jaccard
from src.algorithms.shingling import character_shingles, word_shingles

SUPPORTED_METHODS: tuple[str, ...] = (
    "jaccard",
    "word_jaccard",
    "levenshtein",
    "jaro_winkler",
)


def compute_text_similarity(
    a: str,
    b: str,
    method: str = "jaccard",
    k: int = 3,
) -> float:
    """Compute similarity in ``[0.0, 1.0]`` between two strings.

    Args:
        a: First string.
        b: Second string.
        method: One of ``"jaccard"`` (char k-shingles), ``"word_jaccard"``
            (word k-shingles), ``"levenshtein"`` (normalized edit similarity),
            or ``"jaro_winkler"``.
        k: Shingle size used by Jaccard methods (default ``3``).

    Returns:
        Similarity score in ``[0.0, 1.0]``.

    Raises:
        ValueError: If ``method`` is unknown.
    """
    if method == "jaccard":
        return exact_jaccard(character_shingles(a, k=k), character_shingles(b, k=k))
    if method == "word_jaccard":
        return exact_jaccard(word_shingles(a, k=k), word_shingles(b, k=k))
    if method == "levenshtein":
        return normalized_levenshtein(a, b)
    if method == "jaro_winkler":
        return jaro_winkler(a, b)
    raise ValueError(
        f"unsupported similarity method {method!r}; expected one of {SUPPORTED_METHODS}"
    )


def verify_candidate_pairs(
    items: list[str],
    candidates: set[tuple[int, int]],
    threshold: float = 0.8,
    method: str = "jaccard",
    k: int = 3,
) -> dict[tuple[int, int], float]:
    """Filter candidate index pairs by exact similarity >= ``threshold``.

    Args:
        items: Sequence of text values aligned with candidate indices.
        candidates: Set of canonical index pairs ``(i, j)`` with ``i < j``.
        threshold: Minimum similarity required to accept a pair (in [0, 1]).
        method: Similarity metric passed to :func:`compute_text_similarity`.
        k: Shingle size for Jaccard-based methods.

    Returns:
        Mapping from accepted canonical pair ``(i, j)`` to its exact similarity.

    Raises:
        ValueError: If ``threshold`` is outside ``[0.0, 1.0]`` or ``method``
            is unknown.
    """
    if not (0.0 <= threshold <= 1.0):
        raise ValueError(f"threshold must be in [0.0, 1.0], got {threshold}")
    if method not in SUPPORTED_METHODS:
        raise ValueError(
            f"unsupported similarity method {method!r}; expected one of {SUPPORTED_METHODS}"
        )

    verified: dict[tuple[int, int], float] = {}
    for i, j in sorted(candidates):
        score = compute_text_similarity(items[i], items[j], method=method, k=k)
        if score >= threshold:
            verified[(i, j)] = score
    return verified


def compute_group_similarity(
    members: list[int],
    pair_scores: dict[tuple[int, int], float],
) -> float:
    """Compute representative similarity for a duplicate cluster.

    Defined as the arithmetic mean of exact similarity scores over all
    verified duplicate edges ``(i, j)`` with both endpoints in ``members``,
    rounded to 4 decimal places.

    Args:
        members: Sorted list of member indices in the cluster.
        pair_scores: Verified canonical pair scores ``{(i, j): score}``.

    Returns:
        Mean similarity score in ``[0.0, 1.0]``, or ``0.0`` if no verified
        edges lie inside ``members``.
    """
    member_set = set(members)
    scores = [
        score
        for (i, j), score in pair_scores.items()
        if i in member_set and j in member_set
    ]
    if not scores:
        return 0.0
    return round(sum(scores) / len(scores), 4)
