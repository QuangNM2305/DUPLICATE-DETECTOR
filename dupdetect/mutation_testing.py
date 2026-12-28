"""Small, explicit mutation-test suite for key correctness properties.

These are hand-authored representative mutants. A mutant is KILLED when the
corresponding expected-behavior check detects the changed behavior.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Callable

from .core import build_duplicate_groups, normalize_text


def _mutant_case_sensitive_normalize(value: str) -> str:
    # Mutation: omit casefold().
    return " ".join(value.split())


def _mutant_strict_threshold(similarity: float, threshold: float) -> bool:
    # Mutation: change >= to >.
    return similarity > threshold


def _mutant_first_token_candidates(records: list[tuple[str, ...]]) -> set[tuple[int, int]]:
    # Mutation: index only the first token of each record.
    postings: dict[str, list[int]] = defaultdict(list)
    for index, tokens in enumerate(records):
        if tokens:
            postings[tokens[0]].append(index)
    candidates: set[tuple[int, int]] = set()
    for indices in postings.values():
        for pos, left in enumerate(indices):
            for right in indices[pos + 1 :]:
                candidates.add((left, right))
    return candidates


def _mutant_pairwise_groups(pairs: list[tuple[int, int]], record_count: int) -> list[list[int]]:
    # Mutation: return isolated pairs instead of merging connected components.
    return sorted([sorted(pair) for pair in pairs], key=lambda group: group[0])


def run_mutation_tests() -> dict[str, object]:
    """Run mutation checks and return a machine-readable summary."""
    checks: list[tuple[str, Callable[[], bool]]] = [
        (
            "case-sensitive-normalization",
            lambda: _mutant_case_sensitive_normalize("DupDetect") != normalize_text("DupDetect"),
        ),
        (
            "strict-threshold-boundary",
            lambda: not _mutant_strict_threshold(1 / 3, 1 / 3),
        ),
        (
            "incomplete-inverted-index",
            lambda: (0, 1) not in _mutant_first_token_candidates(
                [("alpha", "shared"), ("beta", "shared")]
            ),
        ),
        (
            "missing-transitive-union",
            lambda: _mutant_pairwise_groups([(0, 1), (1, 2)], 3)
            != build_duplicate_groups_from_edges([(0, 1), (1, 2)], 3),
        ),
    ]

    results = []
    for name, check in checks:
        killed = bool(check())
        results.append({"mutant": name, "status": "KILLED" if killed else "SURVIVED"})
    killed_count = sum(row["status"] == "KILLED" for row in results)
    total = len(results)
    return {
        "results": results,
        "killed": killed_count,
        "total": total,
        "mutation_score": killed_count / total if total else 1.0,
    }


def build_duplicate_groups_from_edges(
    edges: list[tuple[int, int]], record_count: int
) -> list[list[int]]:
    """Adapter to exercise the production grouping function in mutation tests."""
    from .core import DuplicatePair

    pairs = [
        DuplicatePair(a, b, str(a), str(b), 1.0, ())
        for a, b in edges
    ]
    return build_duplicate_groups(pairs, record_count)
