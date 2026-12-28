"""Disjoint Set Union (Union-Find) with path compression and union by rank (T4)."""


class UnionFind:
    """Maintains equivalence classes of near-duplicate documents."""

    def __init__(self, n: int) -> None:
        if n < 0:
            raise ValueError("Number of elements n must be non-negative.")
        self.parent: list[int] = list(range(n))
        self.rank: list[int] = [0] * n

    def find(self, x: int) -> int:
        """Find representative with path compression."""
        if x < 0 or x >= len(self.parent):
            raise IndexError(f"Element index {x} out of range [0, {len(self.parent)}).")
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, a: int, b: int) -> bool:
        """Merge equivalence classes containing a and b. Returns True if merged."""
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

    def clusters(self) -> list[list[int]]:
        """Return all equivalence classes as lists of element indices."""
        groups: dict[int, list[int]] = {}
        for i in range(len(self.parent)):
            root = self.find(i)
            groups.setdefault(root, []).append(i)
        return list(groups.values())
