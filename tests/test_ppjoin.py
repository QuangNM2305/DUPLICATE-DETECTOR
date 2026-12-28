"""Unit and Hypothesis oracle tests for PPJoin (T6)."""

import math

from hypothesis import given, settings, strategies as st
import pytest

from core.ppjoin import ppjoin, ppjoin_with_stats
from core.text_utils import jaccard_similarity, shingle_text


def _brute_force_pairs(
    sets: list[frozenset[str]], threshold: float, empty_value: float = 0.0
) -> list[tuple[int, int, float]]:
    out: list[tuple[int, int, float]] = []
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            if not sets[i] and not sets[j]:
                score = empty_value
            else:
                score = jaccard_similarity(set(sets[i]), set(sets[j]))
            if score >= threshold:
                out.append((i, j, score))
    return out


def test_ppjoin_edge_cases_and_pruning() -> None:
    assert ppjoin([], threshold=0.5) == []
    assert ppjoin([frozenset({"a"})], threshold=0.5) == []

    sets = [
        frozenset({"a", "b", "c", "d"}),
        frozenset({"b", "c", "d", "e"}),
        frozenset({"x", "y", "z", "w"}),
        frozenset(),
        frozenset(),
    ]
    res, stats = ppjoin_with_stats(sets, threshold=0.6, empty_value=1.0)
    assert [(i, j) for i, j, _ in res] == [(0, 1), (3, 4)]
    assert stats.candidate_pairs_checked < stats.total_pairs_possible

    with pytest.raises(ValueError):
        ppjoin(sets, threshold=1.5)
    with pytest.raises(ValueError):
        ppjoin(sets, empty_value=-0.1)


def test_ppjoin_vietnamese_corpus() -> None:
    docs = [
        "Sinh viên Đại học Việt Nhật làm bài tập lớn Toán rời rạc",
        "Sinh viên Trường Đại học Việt Nhật thực hiện bài tập lớn Toán rời rạc",
        "Thuật toán MinHash và LSH phát hiện trùng lặp văn bản",
    ]
    shingles = [frozenset(shingle_text(d, k=2)) for d in docs]
    for tau in (0.0, 0.3, 0.5, 0.8, 1.0):
        actual = ppjoin(shingles, threshold=tau)
        expected = _brute_force_pairs(shingles, threshold=tau)
        assert [(i, j) for i, j, _ in actual] == [(i, j) for i, j, _ in expected]


@given(
    sets=st.lists(st.frozensets(st.integers(0, 20), max_size=12), min_size=0, max_size=10),
    threshold=st.sampled_from([0.0, 0.25, 0.5, 0.6, 0.8, 1.0]),
    empty_value=st.sampled_from([0.0, 1.0]),
)
@settings(max_examples=100)
def test_ppjoin_matches_brute_force_oracle(
    sets: list[frozenset[int]],
    threshold: float,
    empty_value: float,
) -> None:
    str_sets = [frozenset(str(x) for x in s) for s in sets]
    actual = ppjoin(str_sets, threshold=threshold, empty_value=empty_value)
    expected = _brute_force_pairs(str_sets, threshold=threshold, empty_value=empty_value)
    assert [(i, j) for i, j, _ in actual] == [(i, j) for i, j, _ in expected]
    for (_, _, sa), (_, _, se) in zip(actual, expected):
        assert math.isclose(sa, se, rel_tol=1e-12, abs_tol=1e-12)
