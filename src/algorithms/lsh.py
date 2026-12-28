"""Banding-based Locality-Sensitive Hashing (LSH) for MinHash signatures.

Probability Theory:
    Each MinHash signature of length m is partitioned into b bands of r rows
    each (m = b * r). Two documents become a candidate pair if they share an
    identical slice in at least one band. For documents with true Jaccard
    similarity s:

        P(single row matches)            = s
        P(entire band matches)           = s^r
        P(band does not match)           = 1 - s^r
        P(no band matches)               = (1 - s^r)^b
        P(candidate)                     = 1 - (1 - s^r)^b

    This produces an S-curve centered near the approximate threshold:

        t ≈ (1 / b)^(1 / r)

Recall vs. Precision Trade-off (for fixed signature length m = b * r):
    - More bands (larger b, smaller r): shifts t lower -> higher recall (fewer
      false negatives), lower precision (more false-positive candidates).
    - Fewer bands (smaller b, larger r): shifts t higher -> higher precision
      (fewer candidate pairs to verify), lower recall (more missed duplicates).
"""

from __future__ import annotations

from collections import defaultdict


def candidate_probability(similarity: float, bands: int, rows: int) -> float:
    """Compute the theoretical LSH candidate probability 1 - (1 - s^r)^b.

    Args:
        similarity: True Jaccard similarity s in [0.0, 1.0].
        bands: Number of bands b (positive integer).
        rows: Number of rows per band r (positive integer).

    Returns:
        Probability in [0.0, 1.0] that two documents with similarity s
        collide in at least one band.

    Raises:
        ValueError: If parameters are out of valid bounds.
    """
    if not (0.0 <= similarity <= 1.0):
        raise ValueError(f"similarity must be in [0.0, 1.0], got {similarity}")
    if bands < 1:
        raise ValueError(f"bands must be a positive integer, got {bands}")
    if rows < 1:
        raise ValueError(f"rows must be a positive integer, got {rows}")

    return 1.0 - (1.0 - similarity**rows) ** bands


def approximate_threshold(bands: int, rows: int) -> float:
    """Return the approximate S-curve inflection threshold (1 / b)^(1 / r).

    Args:
        bands: Number of bands b (positive integer).
        rows: Number of rows per band r (positive integer).

    Returns:
        Estimated Jaccard similarity threshold in (0.0, 1.0].

    Raises:
        ValueError: If ``bands < 1`` or ``rows < 1``.
    """
    if bands < 1:
        raise ValueError(f"bands must be a positive integer, got {bands}")
    if rows < 1:
        raise ValueError(f"rows must be a positive integer, got {rows}")

    return float((1.0 / bands) ** (1.0 / rows))


def lsh(
    signatures: list[list[int]],
    bands: int = 16,
) -> set[tuple[int, int]]:
    """Generate candidate duplicate pairs using banding-based LSH.

    Args:
        signatures: List of equal-length MinHash signatures.
        bands: Number of bands b. Signature length must be divisible by ``bands``.

    Returns:
        Set of unique canonical candidate index pairs ``(i, j)`` with ``i < j``.

    Raises:
        ValueError: If ``bands < 1``, if signatures have inconsistent or empty
            lengths, or if the signature length is not divisible by ``bands``.

    Complexity:
        Time: O(n * m + sum(|bucket_k|^2)), where n = len(signatures) and
        m = len(signatures[0]).
        Space: O(n * b + |candidates|).
    """
    if bands < 1:
        raise ValueError(f"bands must be a positive integer, got {bands}")

    if not signatures:
        return set()

    sig_len = len(signatures[0])
    if sig_len == 0:
        raise ValueError("signatures must be non-empty")

    for idx, sig in enumerate(signatures):
        if len(sig) != sig_len:
            raise ValueError(
                f"inconsistent signature length at index {idx}: "
                f"expected {sig_len}, got {len(sig)}"
            )

    if sig_len % bands != 0:
        raise ValueError(
            f"signature length ({sig_len}) must be divisible by bands ({bands})"
        )

    rows = sig_len // bands
    candidates: set[tuple[int, int]] = set()

    for band_idx in range(bands):
        start = band_idx * rows
        end = start + rows
        buckets: dict[tuple[int, ...], list[int]] = defaultdict(list)

        for doc_idx, sig in enumerate(signatures):
            band_key = tuple(sig[start:end])
            buckets[band_key].append(doc_idx)

        for bucket in buckets.values():
            bucket_size = len(bucket)
            if bucket_size < 2:
                continue
            for a in range(bucket_size):
                i = bucket[a]
                for b in range(a + 1, bucket_size):
                    j = bucket[b]
                    candidates.add((i, j) if i < j else (j, i))

    return candidates
