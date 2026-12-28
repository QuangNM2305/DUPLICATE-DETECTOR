"""SimHash locality-sensitive hashing and cosine similarity approximation."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
import hashlib
import math

SIMHASH_BITS = 64


def _token_hash64(token: str) -> int:
    digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "big", signed=False)


def simhash_signature(features: Iterable[str], bits: int = SIMHASH_BITS) -> int:
    """Compute a ``bits``-bit SimHash fingerprint from weighted features."""
    if bits <= 0 or bits > 64:
        raise ValueError("bits must be in [1, 64].")
    counts = Counter(features)
    if not counts:
        return 0
    weights = [0] * bits
    for feature, freq in counts.items():
        h = _token_hash64(feature)
        for bit in range(bits):
            if (h >> bit) & 1:
                weights[bit] += freq
            else:
                weights[bit] -= freq
    signature = 0
    for bit, weight in enumerate(weights):
        if weight >= 0:
            signature |= 1 << bit
    return signature


def hamming_distance(sig_a: int, sig_b: int) -> int:
    """Return the Hamming distance between two integer bit fingerprints."""
    return (sig_a ^ sig_b).bit_count()


def simhash_similarity(sig_a: int, sig_b: int, bits: int = SIMHASH_BITS) -> float:
    """Estimate normalized similarity 1 - Hamming(a, b) / bits in [0, 1]."""
    if bits <= 0:
        raise ValueError("bits must be positive.")
    return 1.0 - (hamming_distance(sig_a, sig_b) / bits)


def simhash_cosine_estimate(sig_a: int, sig_b: int, bits: int = SIMHASH_BITS) -> float:
    """Estimate cosine similarity cos(pi * Hamming(a, b) / bits) clamped to [0, 1]."""
    if bits <= 0:
        raise ValueError("bits must be positive.")
    angle = math.pi * (hamming_distance(sig_a, sig_b) / bits)
    return max(0.0, min(1.0, math.cos(angle)))


def exact_cosine_similarity(features_a: Iterable[str], features_b: Iterable[str]) -> float:
    """Compute exact bag-of-features cosine similarity in [0, 1]."""
    ca = Counter(features_a)
    cb = Counter(features_b)
    if not ca or not cb:
        return 0.0
    common = set(ca) & set(cb)
    dot = sum(ca[k] * cb[k] for k in common)
    norm_a = math.sqrt(sum(v * v for v in ca.values()))
    norm_b = math.sqrt(sum(v * v for v in cb.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)
