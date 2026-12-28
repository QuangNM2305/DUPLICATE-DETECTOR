from dupdetect.core import (
    build_duplicate_groups,
    brute_force_pairs,
    detect_duplicates,
    jaccard_similarity,
    normalize_text,
    optimized_pairs,
    prepare_records,
)
from dupdetect.synthetic import generate_synthetic_dataset


def test_normalize_text_unicode_case_and_punctuation():
    assert normalize_text("  HéLLo, WORLD!  ") == "héllo world"


def test_jaccard_similarity_and_empty_sets():
    assert jaccard_similarity({"a", "b"}, {"a", "c"}) == 1 / 3
    assert jaccard_similarity(set(), set()) == 0.0


def test_threshold_is_inclusive_at_boundary():
    rows = [{"id": "A", "content": "a b"}, {"id": "B", "content": "a c"}]
    _, pairs = detect_duplicates(rows, threshold=1 / 3)
    assert len(pairs) == 1


def test_optimized_matches_brute_force_on_fixture():
    rows = [
        {"id": "A", "content": "alpha beta gamma delta"},
        {"id": "B", "content": "alpha beta gamma epsilon"},
        {"id": "C", "content": "weather forecast sunny cloud"},
        {"id": "D", "content": "weather forecast rainy cloud"},
    ]
    prepared = prepare_records(rows)
    optimized = optimized_pairs(prepared, 0.5)
    brute = brute_force_pairs(prepared, 0.5)
    assert {(p.left_index, p.right_index) for p in optimized} == {
        (p.left_index, p.right_index) for p in brute
    }


def test_duplicate_groups_merge_transitively():
    rows = [
        {"id": "A", "content": "alpha beta gamma"},
        {"id": "B", "content": "alpha beta delta"},
        {"id": "C", "content": "alpha beta epsilon"},
        {"id": "D", "content": "unrelated record"},
    ]
    prepared, pairs = detect_duplicates(rows, threshold=0.5)
    groups = build_duplicate_groups(pairs, len(prepared))
    assert groups == [[0, 1, 2]]


def test_empty_documents_are_not_marked_as_duplicates():
    rows = [{"id": "A", "content": ""}, {"id": "B", "content": "   "}]
    _, pairs = detect_duplicates(rows, threshold=0.3)
    assert pairs == []


def test_duplicate_ids_are_made_unique_for_display():
    prepared = prepare_records(
        [{"id": "same", "content": "one"}, {"id": "same", "content": "two"}]
    )
    assert [row.record_id for row in prepared] == ["same", "same#2"]


def test_invalid_threshold_is_rejected():
    rows = [{"id": "A", "content": "alpha"}]
    try:
        detect_duplicates(rows, threshold=0)
    except ValueError as exc:
        assert "(0, 1]" in str(exc)
    else:
        raise AssertionError("Expected ValueError for threshold=0")


def test_seeded_dataset_is_reproducible():
    first = generate_synthetic_dataset(30, duplicate_rate=0.2, seed=123)
    second = generate_synthetic_dataset(30, duplicate_rate=0.2, seed=123)
    assert first == second
