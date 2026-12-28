"""Optimized MinHash, LSH, and duplicate detection pipeline.

Key Optimizations over the Baseline (``src/algorithms/``):
    1. Batch coefficient generation: ``generate_hash_coefficients`` is called
       ONCE per batch instead of once per document.
    2. Shingle hash memoization: a shared ``dict[str, int]`` caches the
       BLAKE2b integer hash for every unique shingle across the corpus,
       eliminating redundant UTF-8 encoding and cryptographic hashing.
    3. Compact signature storage: signatures are stored as unsigned 64-bit
       ``array('Q')`` buffers (8 bytes/value) instead of Python ``list[int]``
       (pointers + heap-allocated int objects, ~36 bytes/value).
    4. Band hashing with ``tobytes()``: LSH slices ``sig[start:end].tobytes()``
       into compact ``bytes`` bucket keys instead of constructing tuples of
       boxed Python integers.
    5. Shingle-set reuse during verification: exact Jaccard verification uses
       the already-computed shingle sets without re-shingling.
"""

from __future__ import annotations

from array import array
from collections import defaultdict
from typing import Any

from src.algorithms.minhash import (
    EMPTY_SIGNATURE_VALUE,
    MERSENNE_PRIME,
    _stable_shingle_hash,
    exact_jaccard,
    generate_hash_coefficients,
)
from src.algorithms.pipeline import _cluster_and_format
from src.algorithms.shingling import character_shingles


def minhash_batch_optimized(
    shingle_sets: list[set[str]],
    num_hashes: int = 128,
    seed: int = 42,
) -> list[array[int]]:
    """Compute compact MinHash signatures for a batch of shingle sets.

    Produces mathematically identical signature values to calling
    :func:`src.algorithms.minhash.minhash` on each shingle set with the same
    ``num_hashes`` and ``seed``, while avoiding repeated RNG setup and
    redundant BLAKE2b hashing across documents.

    Args:
        shingle_sets: List of shingle sets (one per document).
        num_hashes: Number of hash functions (must be >= 1).
        seed: Deterministic seed controlling hash coefficients.

    Returns:
        List of ``array('Q')`` signatures of length ``num_hashes``.

    Raises:
        ValueError: If ``num_hashes < 1``.
    """
    if num_hashes < 1:
        raise ValueError(f"num_hashes must be a positive integer, got {num_hashes}")

    if not shingle_sets:
        return []

    a_coeffs, b_coeffs = generate_hash_coefficients(num_hashes=num_hashes, seed=seed)
    prime = MERSENNE_PRIME
    empty_sig = array("Q", [EMPTY_SIGNATURE_VALUE] * num_hashes)

    shingle_hash_cache: dict[str, int] = {}
    signatures: list[array[int]] = []

    for shingles in shingle_sets:
        if not shingles:
            signatures.append(array("Q", empty_sig))
            continue

        hashed: list[int] = []
        append_hash = hashed.append
        for shingle in shingles:
            cached = shingle_hash_cache.get(shingle)
            if cached is None:
                cached = _stable_shingle_hash(shingle)
                shingle_hash_cache[shingle] = cached
            append_hash(cached)

        sig_vals = [EMPTY_SIGNATURE_VALUE] * num_hashes
        for i in range(num_hashes):
            a = a_coeffs[i]
            b = b_coeffs[i]
            min_val = prime
            for x in hashed:
                v = a * x + b
                h = (v & prime) + (v >> 61)
                if h >= prime:
                    h -= prime
                if h < min_val:
                    min_val = h
            sig_vals[i] = min_val

        signatures.append(array("Q", sig_vals))

    return signatures


def lsh_optimized(
    signatures: list[array[int]],
    bands: int = 16,
) -> set[tuple[int, int]]:
    """Generate candidate pairs using compact byte-slice LSH bucket keys.

    Args:
        signatures: List of equal-length ``array('Q')`` MinHash signatures.
        bands: Number of bands (signature length must be divisible by ``bands``).

    Returns:
        Set of unique canonical candidate index pairs ``(i, j)`` with ``i < j``.

    Raises:
        ValueError: If ``bands < 1``, signatures are empty/inconsistent, or
            signature length is not divisible by ``bands``.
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
        buckets: dict[bytes, list[int]] = defaultdict(list)

        for doc_idx, sig in enumerate(signatures):
            buckets[sig[start:end].tobytes()].append(doc_idx)

        for bucket in buckets.values():
            size = len(bucket)
            if size < 2:
                continue
            for a in range(size):
                i = bucket[a]
                for b in range(a + 1, size):
                    j = bucket[b]
                    candidates.add((i, j) if i < j else (j, i))

    return candidates


def detect_duplicates_optimized(
    records: list[str],
    threshold: float = 0.8,
    num_hashes: int = 128,
    bands: int = 16,
    seed: int = 42,
    shingle_k: int = 3,
) -> dict[str, Any]:
    """Optimized text duplicate detection pipeline matching baseline output.

    Uses batch coefficient generation, shingle hash memoization, compact
    ``array('Q')`` signatures, and ``bytes`` band bucket keys.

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
    signatures = minhash_batch_optimized(
        shingle_sets, num_hashes=num_hashes, seed=seed
    )
    candidates = lsh_optimized(signatures, bands=bands)

    # Free compact signature buffers before clustering.
    del signatures

    verified_pairs: dict[tuple[int, int], float] = {}
    for i, j in sorted(candidates):
        score = exact_jaccard(shingle_sets[i], shingle_sets[j])
        if score >= threshold:
            verified_pairs[(i, j)] = score

    return _cluster_and_format(n, len(candidates), verified_pairs)
