"""Unit and property-based tests for core algorithms (R3)."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from core.text_utils import jaccard_similarity, normalize_vietnamese, shingle_text
from core.union_find import UnionFind


def test_normalize_and_shingle_basic() -> None:
    assert normalize_vietnamese("") == ""
    assert normalize_vietnamese("  Xin   chào, Việt Nam! ") == "xin chào việt nam"
    assert shingle_text("", k=3) == set()
    assert shingle_text("ab", k=3) == {"ab"}
    assert shingle_text("abcd", k=2) == {"ab", "bc", "cd"}
    with pytest.raises(ValueError):
        shingle_text("abc", k=0)


def test_jaccard_similarity_cases() -> None:
    assert jaccard_similarity(set(), set()) == 1.0
    assert jaccard_similarity({"a"}, set()) == 0.0
    assert jaccard_similarity({"a", "b"}, {"b", "c"}) == pytest.approx(1 / 3)


def test_union_find_operations() -> None:
    with pytest.raises(ValueError):
        UnionFind(-1)
    uf = UnionFind(4)
    assert uf.union(0, 1) is True
    assert uf.union(0, 1) is False
    assert uf.union(2, 3) is True
    assert uf.union(0, 2) is True
    assert len(uf.clusters()) == 1
    with pytest.raises(IndexError):
        uf.find(4)


@given(st.lists(st.tuples(st.integers(0, 9), st.integers(0, 9)), max_size=20))
def test_union_find_equivalence_partition(edges: list[tuple[int, int]]) -> None:
    """Property test: clusters form a valid partition of {0..9}."""
    uf = UnionFind(10)
    for u, v in edges:
        uf.union(u, v)
    clusters = uf.clusters()
    flattened = [x for group in clusters for x in group]
    assert sorted(flattened) == list(range(10))
