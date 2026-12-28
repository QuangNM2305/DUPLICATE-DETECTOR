"""Bloom filter implementation using a compact bytearray and double hashing."""

from __future__ import annotations

import hashlib
import math


class BloomFilter:
    """Space-efficient probabilistic set membership filter (no false negatives)."""

    def __init__(self, bit_size: int = 8192, num_hashes: int = 7) -> None:
        if bit_size <= 0:
            raise ValueError("bit_size must be a positive integer.")
        if num_hashes <= 0:
            raise ValueError("num_hashes must be a positive integer.")
        self.bit_size = bit_size
        self.num_hashes = num_hashes
        self._bytes = bytearray((bit_size + 7) // 8)
        self._count = 0

    @classmethod
    def from_capacity(cls, expected_items: int, false_positive_rate: float = 0.01) -> BloomFilter:
        """Size bit array and hash count optimally for target capacity and FP rate."""
        if expected_items <= 0:
            raise ValueError("expected_items must be positive.")
        if not (0.0 < false_positive_rate < 1.0):
            raise ValueError("false_positive_rate must be in (0, 1).")
        m = max(
            8,
            math.ceil(-(expected_items * math.log(false_positive_rate)) / (math.log(2) ** 2)),
        )
        k = max(1, round((m / expected_items) * math.log(2)))
        return cls(bit_size=m, num_hashes=k)

    @property
    def item_count(self) -> int:
        return self._count

    def _positions(self, item: str) -> list[int]:
        raw = item.encode("utf-8")
        digest = hashlib.blake2b(raw, digest_size=16).digest()
        h1 = int.from_bytes(digest[:8], "big")
        h2 = int.from_bytes(digest[8:], "big") | 1  # Ensure odd step.
        m = self.bit_size
        return [(h1 + i * h2) % m for i in range(self.num_hashes)]

    def add(self, item: str) -> None:
        """Insert an element into the Bloom filter."""
        for pos in self._positions(item):
            self._bytes[pos >> 3] |= 1 << (pos & 7)
        self._count += 1

    def contains(self, item: str) -> bool:
        """Return False if definitely absent, True if probably present."""
        return all((self._bytes[pos >> 3] & (1 << (pos & 7))) != 0 for pos in self._positions(item))

    def __contains__(self, item: str) -> bool:
        return self.contains(item)

    def clear(self) -> None:
        """Reset all bits and item counter."""
        self._bytes = bytearray(len(self._bytes))
        self._count = 0

    def theoretical_fp_rate(self) -> float:
        """Return theoretical false positive probability (1 - e^{-kn/m})^k."""
        if self._count == 0:
            return 0.0
        exponent = -(self.num_hashes * self._count) / self.bit_size
        return (1.0 - math.exp(exponent)) ** self.num_hashes
