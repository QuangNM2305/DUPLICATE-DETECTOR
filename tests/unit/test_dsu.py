"""Unit and property-based tests for src.algorithms.dsu."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from src.algorithms.dsu import DSU


class TestDSU:
    """Tests for Disjoint Set Union (Union-Find)."""

    def test_empty_dsu(self) -> None:
        dsu = DSU(0)
        assert dsu.get_components() == []

    def test_isolated_records(self) -> None:
        dsu = DSU(4)
        assert dsu.get_components() == [[0], [1], [2], [3]]
        assert not dsu.connected(0, 1)
        assert dsu.connected(2, 2)

    def test_transitive_merging(self) -> None:
        dsu = DSU(5)
        assert dsu.union(0, 1) is True
        assert dsu.union(1, 2) is True
        # Already merged
        assert dsu.union(0, 2) is False
        assert dsu.connected(0, 2) is True
        assert dsu.get_components() == [[0, 1, 2], [3], [4]]

    def test_union_by_rank_all_branches_and_path_compression(self) -> None:
        dsu = DSU(6)
        # Equal rank merge: rank[0] becomes 1, root=0
        assert dsu.union(0, 1) is True
        # Lower rank into higher rank: rank[2]=0 < rank[0]=1
        assert dsu.union(2, 0) is True
        # Build second tree of rank 1: root=3
        assert dsu.union(3, 4) is True
        # Equal rank=1 merge: rank[0] becomes 2, root=0
        assert dsu.union(0, 3) is True
        # Merge higher-rank root=0 with lower-rank root=5 (triggers root_a > root_b branch)
        assert dsu.union(0, 5) is True

        # Verify path compression compresses deep child directly to root
        root = dsu.find(4)
        assert dsu.parent[4] == root
        assert dsu.get_components() == [[0, 1, 2, 3, 4, 5]]

    def test_negative_size_raises(self) -> None:
        with pytest.raises(ValueError, match="non-negative"):
            DSU(-1)

    @pytest.mark.parametrize("bad_index", [-1, 3, 100])
    def test_out_of_bounds_raises(self, bad_index: int) -> None:
        dsu = DSU(3)
        with pytest.raises(IndexError, match="out of range"):
            dsu.find(bad_index)
        with pytest.raises(IndexError, match="out of range"):
            dsu.union(0, bad_index)

    @given(
        n=st.integers(min_value=1, max_value=20),
        edges=st.lists(
            st.tuples(
                st.integers(min_value=0, max_value=19),
                st.integers(min_value=0, max_value=19),
            ),
            max_size=30,
        ),
    )
    def test_components_form_partition(
        self, n: int, edges: list[tuple[int, int]]
    ) -> None:
        dsu = DSU(n)
        for a, b in edges:
            dsu.union(a % n, b % n)

        components = dsu.get_components()
        flattened = [idx for comp in components for idx in comp]
        assert sorted(flattened) == list(range(n))
        for comp in components:
            assert comp == sorted(comp)
