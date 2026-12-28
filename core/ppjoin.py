"""Positional Prefix Filtering Join (PPJoin, Xiao et al. 2008) for exact Jaccard joins."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Sequence, Set as AbstractSet
from dataclasses import dataclass
import math
from typing import TypeVar

T = TypeVar("T")
_EPS = 1e-12


@dataclass(frozen=True, slots=True)
class PPJoinStats:
    """Diagnostic counters from a PPJoin execution."""

    total_sets: int
    total_pairs_possible: int
    candidate_pairs_checked: int
    matched_pairs: int


def _safe_ceil(value: float) -> int:
    return math.ceil(value - _EPS)


def _exact_jaccard(a: AbstractSet[T], b: AbstractSet[T], empty_value: float) -> float:
    if not a and not b:
        return empty_value
    if not a or not b:
        return 0.0
    inter = (
        sum(1 for item in a if item in b)
        if len(a) <= len(b)
        else sum(1 for item in b if item in a)
    )
    return inter / (len(a) + len(b) - inter)


def _merge_overlap(
    seq_a: tuple[int, ...],
    start_a: int,
    seq_b: tuple[int, ...],
    start_b: int,
    initial_overlap: int,
    required_overlap: int,
) -> int:
    overlap = initial_overlap
    i = start_a
    j = start_b
    len_a = len(seq_a)
    len_b = len(seq_b)
    while i < len_a and j < len_b:
        if overlap + min(len_a - i, len_b - j) < required_overlap:
            return overlap
        va = seq_a[i]
        vb = seq_b[j]
        if va == vb:
            overlap += 1
            i += 1
            j += 1
        elif va < vb:
            i += 1
        else:
            j += 1
    return overlap


def ppjoin_with_stats(
    shingle_sets: Sequence[AbstractSet[T]],
    threshold: float = 0.5,
    *,
    empty_value: float = 0.0,
) -> tuple[list[tuple[int, int, float]], PPJoinStats]:
    """Run PPJoin exact similarity join and return ``(results, stats)``."""
    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, (int, float))
        or not (0.0 <= threshold <= 1.0)
    ):
        raise ValueError(f"threshold must be in [0.0, 1.0], got {threshold!r}")
    if (
        isinstance(empty_value, bool)
        or not isinstance(empty_value, (int, float))
        or not (0.0 <= empty_value <= 1.0)
    ):
        raise ValueError(f"empty_value must be in [0.0, 1.0], got {empty_value!r}")

    min_score = float(threshold)
    empty_sim = float(empty_value)
    n = len(shingle_sets)
    total_possible = (n * (n - 1)) // 2

    if n < 2:
        return [], PPJoinStats(
            total_sets=n, total_pairs_possible=0, candidate_pairs_checked=0, matched_pairs=0
        )

    if min_score == 0.0:
        all_pairs = [
            (i, j, _exact_jaccard(shingle_sets[i], shingle_sets[j], empty_sim))
            for i in range(n)
            for j in range(i + 1, n)
        ]
        return all_pairs, PPJoinStats(
            total_sets=n,
            total_pairs_possible=total_possible,
            candidate_pairs_checked=total_possible,
            matched_pairs=len(all_pairs),
        )

    results: list[tuple[int, int, float]] = []
    empty_indices = [idx for idx, s in enumerate(shingle_sets) if len(s) == 0]
    if len(empty_indices) >= 2 and empty_sim >= min_score:
        for pos_a in range(len(empty_indices)):
            for pos_b in range(pos_a + 1, len(empty_indices)):
                results.append((empty_indices[pos_a], empty_indices[pos_b], empty_sim))

    non_empty_indices = [idx for idx, s in enumerate(shingle_sets) if len(s) > 0]
    if len(non_empty_indices) < 2:
        results.sort(key=lambda item: (item[0], item[1]))
        return results, PPJoinStats(
            total_sets=n,
            total_pairs_possible=total_possible,
            candidate_pairs_checked=0,
            matched_pairs=len(results),
        )

    doc_freq: Counter[T] = Counter()
    for idx in non_empty_indices:
        doc_freq.update(shingle_sets[idx])

    ordered_tokens = sorted(doc_freq.keys(), key=lambda tok: (doc_freq[tok], repr(tok)))
    token_to_id: dict[T, int] = {tok: tid for tid, tok in enumerate(ordered_tokens)}

    encoded_records: list[tuple[int, tuple[int, ...]]] = [
        (idx, tuple(sorted(token_to_id[tok] for tok in shingle_sets[idx])))
        for idx in non_empty_indices
    ]
    encoded_records.sort(key=lambda item: (len(item[1]), item[0]))

    inverted_index: dict[int, list[tuple[int, int]]] = defaultdict(list)
    candidates_checked = 0

    for rec_pos, (orig_x, tokens_x) in enumerate(encoded_records):
        len_x = len(tokens_x)
        min_len_y = _safe_ceil(min_score * len_x)
        min_overlap_x = max(1, _safe_ceil(min_score * len_x))
        probe_prefix_len = min(len_x, max(1, len_x - min_overlap_x + 1))

        candidate_state: dict[int, tuple[int, int, int] | None] = {}
        for pos_x in range(probe_prefix_len):
            postings = inverted_index.get(tokens_x[pos_x])
            if not postings:
                continue
            for rec_pos_y, pos_y in postings:
                if rec_pos_y in candidate_state and candidate_state[rec_pos_y] is None:
                    continue
                _, tokens_y = encoded_records[rec_pos_y]
                len_y = len(tokens_y)
                if len_y < min_len_y:
                    candidate_state[rec_pos_y] = None
                    continue
                alpha = max(1, _safe_ceil((min_score / (1.0 + min_score)) * (len_x + len_y)))
                prev = candidate_state.get(rec_pos_y)
                prev_overlap = 0 if prev is None else prev[0]
                if prev_overlap + min(len_x - pos_x, len_y - pos_y) < alpha:
                    candidate_state[rec_pos_y] = None
                else:
                    candidate_state[rec_pos_y] = (prev_overlap + 1, pos_x, pos_y)

        for rec_pos_y, state in candidate_state.items():
            if state is None:
                continue
            candidates_checked += 1
            prefix_overlap, last_px, last_py = state
            orig_y, tokens_y = encoded_records[rec_pos_y]
            len_y = len(tokens_y)
            alpha = max(1, _safe_ceil((min_score / (1.0 + min_score)) * (len_x + len_y)))
            if prefix_overlap + min(len_x - last_px - 1, len_y - last_py - 1) < alpha:
                continue
            total_overlap = _merge_overlap(
                tokens_x, last_px + 1, tokens_y, last_py + 1, prefix_overlap, alpha
            )
            score = total_overlap / (len_x + len_y - total_overlap)
            if score >= min_score:
                pair_i, pair_j = (orig_x, orig_y) if orig_x < orig_y else (orig_y, orig_x)
                results.append((pair_i, pair_j, score))

        min_overlap_index = max(1, _safe_ceil(((2.0 * min_score) / (1.0 + min_score)) * len_x))
        index_prefix_len = min(len_x, max(1, len_x - min_overlap_index + 1))
        for pos_x in range(index_prefix_len):
            inverted_index[tokens_x[pos_x]].append((rec_pos, pos_x))

    results.sort(key=lambda item: (item[0], item[1]))
    stats = PPJoinStats(
        total_sets=n,
        total_pairs_possible=total_possible,
        candidate_pairs_checked=candidates_checked,
        matched_pairs=len(results),
    )
    return results, stats


def ppjoin(
    shingle_sets: Sequence[AbstractSet[T]],
    threshold: float = 0.5,
    *,
    empty_value: float = 0.0,
) -> list[tuple[int, int, float]]:
    """Run PPJoin exact set similarity join and return ``(i, j, similarity)`` pairs."""
    results, _ = ppjoin_with_stats(shingle_sets, threshold=threshold, empty_value=empty_value)
    return results
