"""MinHash signature generation and Jaccard similarity estimation.

Mathematical Basis:
    Given two finite sets A and B and a uniformly random permutation h over
    the universe U:

        P(min(h(A)) == min(h(B))) = |A ∩ B| / |A ∪ B| = J(A, B)

    Using a universal linear hash family over the prime field F_p where
    p = 2^61 - 1 (a Mersenne prime):

        h_i(x) = (a_i * x + b_i) mod p

    with a_i sampled uniformly from [1, p - 1] and b_i from [0, p - 1] using
    a deterministic seed. Each shingle is mapped deterministically to a
    64-bit integer via BLAKE2b before hashing, avoiding Python's per-process
    hash randomization.

Variance and Error:
    The signature estimator over m = num_hashes independent hash functions is
    unbiased with variance:

        Var(J_hat) = J(A, B) * (1 - J(A, B)) / m

    and standard error at most 1 / (2 * sqrt(m)) (≈ 0.0442 for m = 128).

Empty Set Convention:
    Both empty sets map to the sentinel signature [p, ..., p]. Because every
    real hash output lies in [0, p - 1], the sentinel never collides with a
    non-empty shingle hash. Thus:
        - exact_jaccard(set(), set()) == 1.0
        - estimate_jaccard(minhash(set()), minhash(set())) == 1.0
        - exact_jaccard(set(), non_empty) == 0.0
        - estimate_jaccard(minhash(set()), minhash(non_empty)) == 0.0
"""

from __future__ import annotations

import hashlib
import random

# Mersenne prime 2^61 - 1: fast modulo behavior and negligible collisions.
MERSENNE_PRIME: int = (1 << 61) - 1

# Sentinel placed in every slot of an empty-set signature.
# Outside the range [0, MERSENNE_PRIME - 1] of valid hash outputs.
EMPTY_SIGNATURE_VALUE: int = MERSENNE_PRIME


def _stable_shingle_hash(shingle: str) -> int:
    """Map a shingle string deterministically to an integer in [0, p - 1]."""
    digest = hashlib.blake2b(shingle.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, byteorder="big") % MERSENNE_PRIME


def generate_hash_coefficients(
    num_hashes: int = 128,
    seed: int = 42,
) -> tuple[list[int], list[int]]:
    """Generate deterministic linear hash coefficients (a, b) mod p.

    Args:
        num_hashes: Number of hash functions to generate. Must be >= 1.
        seed: Random seed controlling reproducibility.

    Returns:
        A tuple ``(a_coeffs, b_coeffs)`` where each list has length
        ``num_hashes``, ``a_i in [1, p - 1]``, and ``b_i in [0, p - 1]``.

    Raises:
        ValueError: If ``num_hashes < 1``.
    """
    if num_hashes < 1:
        raise ValueError(f"num_hashes must be a positive integer, got {num_hashes}")

    rng = random.Random(seed)
    upper = MERSENNE_PRIME - 1
    a_coeffs = [rng.randint(1, upper) for _ in range(num_hashes)]
    b_coeffs = [rng.randint(0, upper) for _ in range(num_hashes)]
    return a_coeffs, b_coeffs


def minhash(
    shingles: set[str],
    num_hashes: int = 128,
    seed: int = 42,
) -> list[int]:
    """Compute a MinHash signature for a set of shingles.

    Args:
        shingles: Set of string shingles representing a document.
        num_hashes: Signature length (number of hash functions). Must be >= 1.
        seed: Seed for deterministic hash family generation.

    Returns:
        A list of ``num_hashes`` integers representing the MinHash signature.
        For an empty shingle set, returns ``[EMPTY_SIGNATURE_VALUE] * num_hashes``.

    Raises:
        ValueError: If ``num_hashes < 1``.

    Complexity:
        Time: O(|S| * m), Space: O(|S| + m), where |S| = len(shingles) and
        m = num_hashes.
    """
    if num_hashes < 1:
        raise ValueError(f"num_hashes must be a positive integer, got {num_hashes}")

    if not shingles:
        return [EMPTY_SIGNATURE_VALUE] * num_hashes

    a_coeffs, b_coeffs = generate_hash_coefficients(num_hashes=num_hashes, seed=seed)
    hashed_shingles = [_stable_shingle_hash(s) for s in shingles]

    prime = MERSENNE_PRIME
    signature = [EMPTY_SIGNATURE_VALUE] * num_hashes
    for i in range(num_hashes):
        a = a_coeffs[i]
        b = b_coeffs[i]
        min_val = prime
        for x in hashed_shingles:
            h = (a * x + b) % prime
            if h < min_val:
                min_val = h
        signature[i] = min_val

    return signature


def estimate_jaccard(sig_a: list[int], sig_b: list[int]) -> float:
    """Estimate Jaccard similarity from two MinHash signatures.

    Args:
        sig_a: First MinHash signature.
        sig_b: Second MinHash signature.

    Returns:
        Fraction of matching signature positions, in [0.0, 1.0].

    Raises:
        ValueError: If signatures are empty or have different lengths.

    Complexity:
        Time: O(m), Space: O(1), where m = len(sig_a).
    """
    if not sig_a or not sig_b:
        raise ValueError("signatures must be non-empty")
    if len(sig_a) != len(sig_b):
        raise ValueError(
            f"signature lengths must match, got {len(sig_a)} and {len(sig_b)}"
        )

    matches = sum(1 for x, y in zip(sig_a, sig_b) if x == y)
    return matches / len(sig_a)


def exact_jaccard(a: set[str], b: set[str]) -> float:
    """Compute the exact Jaccard similarity |A ∩ B| / |A ∪ B|.

    Follows the convention that two empty sets have similarity 1.0.

    Args:
        a: First shingle set.
        b: Second shingle set.

    Returns:
        Exact Jaccard similarity in [0.0, 1.0].

    Complexity:
        Time: O(|A| + |B|), Space: O(1) auxiliary.
    """
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0

    intersection_size = len(a.intersection(b))
    union_size = len(a) + len(b) - intersection_size
    return intersection_size / union_size
