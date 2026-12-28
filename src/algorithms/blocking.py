"""Blocking strategies for structured duplicate detection records.

Recall vs. Efficiency Trade-off:
    Comparing all n * (n - 1) / 2 pairs is O(n^2) and impractical for large
    datasets. Blocking partitions or sorts records so only records sharing a
    blocking key (or falling inside a sorted neighborhood window) become
    candidate pairs:
        - Exact blocking: highest efficiency when keys are discriminative,
          but any typo/variation in the blocking key causes missed duplicates
          (lower recall).
        - Key-based blocking: generalizes exact blocking with a custom key
          normalization function (e.g., phonetic code, prefix, postal code)
          to balance recall and bucket size.
        - Sorted neighborhood blocking: sorts records by a normalized key and
          slides a window of size ``w``, catching near-key variations with
          O(n log n + n * w) complexity while controlling pair growth.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable


def _normalize_key_value(value: Any) -> str | None:
    """Convert a blocking key value to a normalized string, or None if missing."""
    if value is None:
        return None
    normalized = str(value).strip().lower()
    return normalized if normalized else None


def exact_blocking(
    records: list[dict[str, Any]],
    key: str,
) -> dict[str, list[int]]:
    """Group record indices by the exact normalized value of ``key``.

    Records missing ``key`` or having ``None`` / empty-string values are
    skipped rather than falsely grouped together.

    Args:
        records: List of structured record dictionaries.
        key: Dictionary field name to block on.

    Returns:
        Mapping from normalized block key string to list of record indices.

    Complexity:
        Time: O(n), Space: O(n), where n = len(records).
    """
    blocks: dict[str, list[int]] = defaultdict(list)
    for idx, record in enumerate(records):
        if key not in record:
            continue
        block_key = _normalize_key_value(record[key])
        if block_key is not None:
            blocks[block_key].append(idx)
    return dict(blocks)


def key_based_blocking(
    records: list[dict[str, Any]],
    key_fn: Callable[[dict[str, Any]], str | None],
) -> dict[str, list[int]]:
    """Group record indices using a caller-supplied blocking key function.

    Records for which ``key_fn`` returns ``None`` or whitespace-only text are
    excluded from blocking.

    Args:
        records: List of structured record dictionaries.
        key_fn: Callable returning a blocking key string or ``None``.

    Returns:
        Mapping from normalized block key string to list of record indices.

    Complexity:
        Time: O(n * C_key), Space: O(n), where C_key is the cost of ``key_fn``.
    """
    blocks: dict[str, list[int]] = defaultdict(list)
    for idx, record in enumerate(records):
        block_key = _normalize_key_value(key_fn(record))
        if block_key is not None:
            blocks[block_key].append(idx)
    return dict(blocks)


def generate_blocking_pairs(
    records: list[dict[str, Any]],
    key: str,
) -> set[tuple[int, int]]:
    """Generate unique canonical candidate pairs from exact blocking on ``key``.

    Args:
        records: List of structured record dictionaries.
        key: Dictionary field name to block on.

    Returns:
        Set of canonical index pairs ``(i, j)`` with ``i < j``.

    Complexity:
        Time: O(n + sum(|block_k|^2)), Space: O(n + |pairs|).
    """
    blocks = exact_blocking(records, key)
    pairs: set[tuple[int, int]] = set()
    for indices in blocks.values():
        size = len(indices)
        if size < 2:
            continue
        for a in range(size):
            i = indices[a]
            for b in range(a + 1, size):
                j = indices[b]
                pairs.add((i, j) if i < j else (j, i))
    return pairs


def sorted_neighborhood_blocking(
    records: list[dict[str, Any]],
    key: str,
    window_size: int = 3,
) -> set[tuple[int, int]]:
    """Generate candidate pairs using the sorted neighborhood method.

    Records with a non-missing value for ``key`` are sorted lexicographically
    by their normalized key. For each position ``p``, pairs are generated with
    records at positions ``p + 1`` through ``min(p + window_size - 1, m - 1)``.

    Args:
        records: List of structured record dictionaries.
        key: Dictionary field name used as the sort key.
        window_size: Sliding window width (must be >= 2 to form pairs).

    Returns:
        Set of canonical index pairs ``(i, j)`` with ``i < j``.

    Raises:
        ValueError: If ``window_size < 1``.

    Complexity:
        Time: O(n log n + n * window_size), Space: O(n * window_size).
    """
    if window_size < 1:
        raise ValueError(f"window_size must be a positive integer, got {window_size}")

    keyed: list[tuple[str, int]] = []
    for idx, record in enumerate(records):
        if key not in record:
            continue
        sort_key = _normalize_key_value(record[key])
        if sort_key is not None:
            keyed.append((sort_key, idx))

    if len(keyed) < 2 or window_size == 1:
        return set()

    keyed.sort(key=lambda item: (item[0], item[1]))
    pairs: set[tuple[int, int]] = set()
    n = len(keyed)
    for pos in range(n):
        idx_a = keyed[pos][1]
        limit = min(n, pos + window_size)
        for next_pos in range(pos + 1, limit):
            idx_b = keyed[next_pos][1]
            pairs.add((idx_a, idx_b) if idx_a < idx_b else (idx_b, idx_a))
    return pairs
