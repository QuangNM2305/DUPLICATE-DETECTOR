"""Unit tests for F2 (SimHash), F4 (BloomFilter), and F5 (Winnowing)."""

import pytest

from core.bloom_filter import BloomFilter
from core.simhash import (
    exact_cosine_similarity,
    hamming_distance,
    simhash_cosine_estimate,
    simhash_signature,
    simhash_similarity,
)
from core.winnowing import (
    compare_code_sources,
    normalize_code_tokens,
    winnowing_fingerprints,
)


def test_bloom_filter_no_false_negatives_and_fp_rate() -> None:
    bf = BloomFilter.from_capacity(expected_items=200, false_positive_rate=0.01)
    assert bf.theoretical_fp_rate() == 0.0
    items = [f"doc_{i}" for i in range(200)]
    for item in items:
        bf.add(item)
    assert bf.item_count == 200
    assert all(item in bf for item in items)
    assert 0.0 < bf.theoretical_fp_rate() < 0.05

    absent_fp = sum(1 for i in range(200, 700) if bf.contains(f"doc_{i}"))
    assert absent_fp / 500 < 0.05

    bf.clear()
    assert bf.item_count == 0
    assert not bf.contains("doc_0")


def test_bloom_filter_invalid_args() -> None:
    with pytest.raises(ValueError):
        BloomFilter(bit_size=0)
    with pytest.raises(ValueError):
        BloomFilter(num_hashes=0)
    with pytest.raises(ValueError):
        BloomFilter.from_capacity(0)
    with pytest.raises(ValueError):
        BloomFilter.from_capacity(10, false_positive_rate=1.0)


def test_simhash_and_cosine_similarity() -> None:
    a = ["hệ", "thống", "phát", "hiện", "trùng", "lặp", "tiếng", "việt"]
    b = ["hệ", "thống", "phát", "hiện", "trùng", "lặp", "văn", "bản"]
    c = ["tối", "ưu", "hóa", "đồ", "thị", "cây", "khung", "nhỏ", "nhất"]

    sa = simhash_signature(a)
    sb = simhash_signature(b)
    sc = simhash_signature(c)

    assert hamming_distance(sa, sa) == 0
    assert simhash_similarity(sa, sa) == 1.0
    assert simhash_cosine_estimate(sa, sa) == pytest.approx(1.0)
    assert simhash_similarity(sa, sb) > simhash_similarity(sa, sc)
    assert exact_cosine_similarity(a, b) > exact_cosine_similarity(a, c)
    assert exact_cosine_similarity([], a) == 0.0
    assert simhash_signature([]) == 0


def test_simhash_invalid_args() -> None:
    with pytest.raises(ValueError):
        simhash_signature(["a"], bits=0)
    with pytest.raises(ValueError):
        simhash_similarity(0, 0, bits=0)
    with pytest.raises(ValueError):
        simhash_cosine_estimate(0, 0, bits=0)


def test_winnowing_python_renamed_identifiers_and_comments() -> None:
    py_a = """
    # Calculate sum
    def sum_list(nums):
        total = 0
        for x in nums:
            total += x
        return total
    """
    py_b = """
    def cong_mang(arr):
        # renamed variables and comment
        s = 0
        for item in arr:
            s += item
        return s
    """
    res = compare_code_sources(py_a, py_b, language="python", k_gram=5, window_w=4)
    assert res.similarity == pytest.approx(1.0)
    assert res.matched_fingerprints >= 1
    assert res.matched_token_indices_a
    assert res.matched_token_indices_b


def test_winnowing_cpp_strips_comments_and_normalizes() -> None:
    cpp_a = "int add(int a, int b) { /* sum */ return a + b; }"
    cpp_b = "int sum(int x, int y) { // add two\n return x + y; }"
    tokens_a = normalize_code_tokens(cpp_a, language="cpp")
    tokens_b = normalize_code_tokens(cpp_b, language="cpp")
    assert tokens_a == tokens_b

    res = compare_code_sources(cpp_a, cpp_b, language="cpp", k_gram=4, window_w=3)
    assert res.similarity == pytest.approx(1.0)


def test_winnowing_edge_cases() -> None:
    assert winnowing_fingerprints([], k_gram=5, window_w=4) == []
    assert len(winnowing_fingerprints(["ID", "NUM"], k_gram=5, window_w=4)) == 1
    with pytest.raises(ValueError):
        normalize_code_tokens("x = 1", language="rust")
    with pytest.raises(ValueError):
        winnowing_fingerprints(["ID"], k_gram=0)
    with pytest.raises(ValueError):
        winnowing_fingerprints(["ID"], window_w=0)
