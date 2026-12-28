"""Disjoint Set Union (Union-Find) for transitive duplicate clustering.

Implements iterative path compression and union by rank so that both
``find`` and ``union`` run in amortized O(alpha(n)) time, where alpha is
the inverse Ackermann function (<= 4 for all practical n).

Space Complexity:
    O(n) for parent and rank arrays.
"""

from __future__ import annotations

from collections import defaultdict


class DSU:
    """Disjoint Set Union data structure over integer node IDs ``0 .. n - 1``."""

    def __init__(self, n: int) -> None:
        """Initialize ``n`` isolated singleton sets.

        Args:
            n: Number of elements (must be non-negative).

        Raises:
            ValueError: If ``n < 0``.
        """
        if n < 0:
            raise ValueError(f"n must be non-negative, got {n}")
        self.n = n
        self.parent: list[int] = list(range(n))
        self.rank: list[int] = [0] * n

    def _validate_index(self, x: int) -> None:
        """Raise IndexError if ``x`` is outside ``[0, n - 1]``."""
        if not (0 <= x < self.n):
            raise IndexError(f"index {x} out of range for DSU of size {self.n}")

    def find(self, x: int) -> int:
        """Return the representative root of the component containing ``x``.

        Uses iterative path compression to flatten the tree without risking
        Python recursion limits on large chains.

        Args:
            x: Element index in ``[0, n - 1]``.

        Returns:
            Representative root index.

        Raises:
            IndexError: If ``x`` is out of bounds.
        """
        self._validate_index(x)
        root = x
        while self.parent[root] != root:
            root = self.parent[root]

        curr = x
        while self.parent[curr] != root:
            nxt = self.parent[curr]
            self.parent[curr] = root
            curr = nxt

        return root

    def union(self, a: int, b: int) -> bool:
        """Merge the components containing ``a`` and ``b`` using union by rank.

        Args:
            a: First element index in ``[0, n - 1]``.
            b: Second element index in ``[0, n - 1]``.

        Returns:
            ``True`` if two distinct components were merged, ``False`` if
            ``a`` and ``b`` were already in the same component.

        Raises:
            IndexError: If ``a`` or ``b`` is out of bounds.
        """
        root_a = self.find(a)
        root_b = self.find(b)
        if root_a == root_b:
            return False

        if self.rank[root_a] < self.rank[root_b]:
            self.parent[root_a] = root_b
        elif self.rank[root_a] > self.rank[root_b]:
            self.parent[root_b] = root_a
        else:
            self.parent[root_b] = root_a
            self.rank[root_a] += 1

        return True

    def connected(self, a: int, b: int) -> bool:
        """Return ``True`` if ``a`` and ``b`` belong to the same component."""
        return self.find(a) == self.find(b)

    def get_components(self) -> list[list[int]]:
        """Extract all connected components in deterministic sorted order.

        Includes isolated singleton records as single-element lists.

        Returns:
            List of components, where each component is a sorted list of
            member indices, and components are sorted by their first index.

        Complexity:
            Time: O(n * alpha(n)), Space: O(n).
        """
        groups: dict[int, list[int]] = defaultdict(list)
        for idx in range(self.n):
            groups[self.find(idx)].append(idx)

        components = list(groups.values())
        components.sort(key=lambda comp: comp[0])
        return components
