"""Unified duplicate detection pipelines for text and structured records.

Output Semantics:
    - ``duplicate_groups``: list of dicts with keys ``group_id`` (1-indexed),
      ``records`` (sorted member indices, length >= 2), and ``similarity``
      (mean exact similarity across all verified pairs inside the group,
      rounded to 4 decimal places).
    - ``total_records``: total number of input records ``len(records)``.
    - ``duplicate_count``: total number of record indices belonging to any
      duplicate group (i.e., ``sum(len(g["records"]) for g in duplicate_groups)``).
    - ``candidate_pairs``: number of candidate pairs generated BEFORE exact
      similarity verification.

Note on Approximate Recall:
    ``detect_duplicates`` uses MinHash + banding LSH for sub-quadratic
    candidate generation. LSH is probabilistic and is NOT guaranteed to
    recover every pair above ``threshold``. Use
    :func:`detect_duplicates_brute_force` as the exact ground-truth baseline.
"""

from __future__ import annotations

from typing import Any

from src.algorithms.blocking import (
    generate_blocking_pairs,
    sorted_neighborhood_blocking,
)
from src.algorithms.dsu import DSU
from src.algorithms.lsh import lsh
from src.algorithms.minhash import exact_jaccard, minhash
from src.algorithms.shingling import character_shingles
from src.algorithms.similarity import (
    compute_group_similarity,
    verify_candidate_pairs,
)


def _cluster_and_format(
    total_records: int,
    candidate_count: int,
    verified_pairs: dict[tuple[int, int], float],
) -> dict[str, Any]:
    """Build duplicate groups via DSU and return the standard result dict."""
    dsu = DSU(total_records)
    for i, j in verified_pairs:
        dsu.union(i, j)

    components = [comp for comp in dsu.get_components() if len(comp) >= 2]
    duplicate_groups: list[dict[str, Any]] = []
    duplicate_count = 0

    for group_id, members in enumerate(components, start=1):
        duplicate_count += len(members)
        duplicate_groups.append(
            {
                "group_id": group_id,
                "records": members,
                "similarity": compute_group_similarity(members, verified_pairs),
            }
        )

    return {
        "duplicate_groups": duplicate_groups,
        "total_records": total_records,
        "duplicate_count": duplicate_count,
        "candidate_pairs": candidate_count,
    }


def detect_duplicates(
    records: list[str],
    threshold: float = 0.8,
    num_hashes: int = 128,
    bands: int = 16,
    seed: int = 42,
    shingle_k: int = 3,
) -> dict[str, Any]:
    """Detect near-duplicate text documents using Shingling + MinHash + LSH + DSU.

    Candidate generation (LSH) is kept separate from exact Jaccard verification
    and transitive clustering (DSU).

    Args:
        records: List of text documents.
        threshold: Exact Jaccard similarity threshold in ``[0.0, 1.0]``.
        num_hashes: MinHash signature length (must be divisible by ``bands``).
        bands: Number of LSH bands.
        seed: Deterministic seed for MinHash hash family generation.
        shingle_k: Character shingle length.

    Returns:
        Dictionary with ``duplicate_groups``, ``total_records``,
        ``duplicate_count``, and ``candidate_pairs``.

    Raises:
        ValueError: If ``threshold`` is outside ``[0.0, 1.0]`` or LSH/MinHash
            parameters are invalid.
    """
    if not (0.0 <= threshold <= 1.0):
        raise ValueError(f"threshold must be in [0.0, 1.0], got {threshold}")

    n = len(records)
    if n < 2:
        return {
            "duplicate_groups": [],
            "total_records": n,
            "duplicate_count": 0,
            "candidate_pairs": 0,
        }

    shingle_sets = [character_shingles(text, k=shingle_k) for text in records]
    signatures = [
        minhash(shingles, num_hashes=num_hashes, seed=seed)
        for shingles in shingle_sets
    ]
    candidates = lsh(signatures, bands=bands)

    verified_pairs: dict[tuple[int, int], float] = {}
    for i, j in sorted(candidates):
        score = exact_jaccard(shingle_sets[i], shingle_sets[j])
        if score >= threshold:
            verified_pairs[(i, j)] = score

    return _cluster_and_format(n, len(candidates), verified_pairs)


def detect_duplicates_brute_force(
    records: list[str],
    threshold: float = 0.8,
    shingle_k: int = 3,
) -> dict[str, Any]:
    """Detect all duplicate text documents via exhaustive O(n^2) comparison.

    Serves as the exact ground-truth baseline for evaluating LSH recall and
    end-to-end clustering correctness.

    Args:
        records: List of text documents.
        threshold: Exact Jaccard similarity threshold in ``[0.0, 1.0]``.
        shingle_k: Character shingle length.

    Returns:
        Dictionary with ``duplicate_groups``, ``total_records``,
        ``duplicate_count``, and ``candidate_pairs``.

    Raises:
        ValueError: If ``threshold`` is outside ``[0.0, 1.0]``.
    """
    if not (0.0 <= threshold <= 1.0):
        raise ValueError(f"threshold must be in [0.0, 1.0], got {threshold}")

    n = len(records)
    if n < 2:
        return {
            "duplicate_groups": [],
            "total_records": n,
            "duplicate_count": 0,
            "candidate_pairs": 0,
        }

    shingle_sets = [character_shingles(text, k=shingle_k) for text in records]
    verified_pairs: dict[tuple[int, int], float] = {}
    candidate_count = n * (n - 1) // 2

    for i in range(n):
        for j in range(i + 1, n):
            score = exact_jaccard(shingle_sets[i], shingle_sets[j])
            if score >= threshold:
                verified_pairs[(i, j)] = score

    return _cluster_and_format(n, candidate_count, verified_pairs)


def detect_structured_duplicates(
    records: list[dict[str, Any]],
    blocking_key: str,
    compare_field: str,
    threshold: float = 0.8,
    method: str = "jaro_winkler",
    window_size: int | None = None,
) -> dict[str, Any]:
    """Detect duplicate structured records via Blocking + String Similarity + DSU.

    Args:
        records: List of structured record dictionaries.
        blocking_key: Field name used for exact or sorted-neighborhood blocking.
        compare_field: Field name whose string value is compared for similarity.
        threshold: Minimum similarity score in ``[0.0, 1.0]``.
        method: Similarity metric (``"jaro_winkler"``, ``"levenshtein"``,
            ``"jaccard"``, or ``"word_jaccard"``).
        window_size: If provided, uses sorted-neighborhood blocking with this
            window size; otherwise uses exact blocking on ``blocking_key``.

    Returns:
        Dictionary with ``duplicate_groups``, ``total_records``,
        ``duplicate_count``, and ``candidate_pairs``.

    Raises:
        ValueError: If ``threshold`` is outside ``[0.0, 1.0]`` or ``method``
            / ``window_size`` is invalid.
    """
    if not (0.0 <= threshold <= 1.0):
        raise ValueError(f"threshold must be in [0.0, 1.0], got {threshold}")

    n = len(records)
    if n < 2:
        return {
            "duplicate_groups": [],
            "total_records": n,
            "duplicate_count": 0,
            "candidate_pairs": 0,
        }

    if window_size is not None:
        candidates = sorted_neighborhood_blocking(
            records, blocking_key, window_size=window_size
        )
    else:
        candidates = generate_blocking_pairs(records, blocking_key)

    values = [str(record.get(compare_field) or "") for record in records]
    verified_pairs = verify_candidate_pairs(
        items=values,
        candidates=candidates,
        threshold=threshold,
        method=method,
    )

    return _cluster_and_format(n, len(candidates), verified_pairs)
