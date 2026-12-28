"""Core duplicate-detection logic for DupDetect.

The reference implementation uses token-set Jaccard similarity. The optimized
implementation uses an inverted index to avoid comparing pairs that share no
terms. For thresholds > 0, a pair with a positive Jaccard score must share at
least one token, so this candidate-generation step is exact (not approximate).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import re
import unicodedata
from typing import Iterable, Mapping, Sequence


@dataclass(frozen=True)
class PreparedRecord:
    index: int
    record_id: str
    title: str
    content: str
    tokens: frozenset[str]


@dataclass(frozen=True)
class DuplicatePair:
    left_index: int
    right_index: int
    left_id: str
    right_id: str
    similarity: float
    common_tokens: tuple[str, ...]

    @property
    def explanation(self) -> str:
        shared = ", ".join(self.common_tokens[:8]) or "không có"
        suffix = "…" if len(self.common_tokens) > 8 else ""
        return (
            f"Hai tài liệu có {len(self.common_tokens)} token chung; "
            f"Jaccard = {self.similarity:.3f}. Token chung: {shared}{suffix}."
        )


def normalize_text(value: object) -> str:
    """Normalize Unicode, case, punctuation and whitespace for comparison."""
    text = unicodedata.normalize("NFKC", "" if value is None else str(value)).casefold()
    chars = [" " if unicodedata.category(ch).startswith("P") else ch for ch in text]
    return " ".join(re.findall(r"\w+", "".join(chars), flags=re.UNICODE))


def tokenize(value: object) -> frozenset[str]:
    return frozenset(normalize_text(value).split())


def jaccard_similarity(left: Iterable[str], right: Iterable[str]) -> float:
    """Return J(A,B) = |A intersect B| / |A union B|; empty/empty is 0."""
    a, b = set(left), set(right)
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def prepare_records(
    records: Sequence[Mapping[str, object]],
    content_field: str = "content",
    id_field: str = "id",
    title_field: str = "title",
) -> list[PreparedRecord]:
    """Convert input mappings into immutable records with unique display IDs."""
    prepared: list[PreparedRecord] = []
    seen_ids: dict[str, int] = {}
    for index, row in enumerate(records):
        content = "" if row.get(content_field) is None else str(row.get(content_field, ""))
        raw_id = row.get(id_field)
        base_id = str(raw_id).strip() if raw_id is not None and str(raw_id).strip() else f"R{index + 1:04d}"
        seen_ids[base_id] = seen_ids.get(base_id, 0) + 1
        unique_id = base_id if seen_ids[base_id] == 1 else f"{base_id}#{seen_ids[base_id]}"
        raw_title = row.get(title_field) if title_field else ""
        title = "" if raw_title is None else str(raw_title)
        prepared.append(
            PreparedRecord(
                index=index,
                record_id=unique_id,
                title=title,
                content=content,
                tokens=tokenize(content),
            )
        )
    return prepared


def _validate_threshold(threshold: float) -> None:
    if not 0 < threshold <= 1:
        raise ValueError("threshold phải nằm trong khoảng (0, 1].")


def brute_force_pairs(
    records: Sequence[PreparedRecord], threshold: float = 0.8
) -> list[DuplicatePair]:
    """Reference algorithm: compare every unordered pair of records."""
    _validate_threshold(threshold)
    results: list[DuplicatePair] = []
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            left, right = records[i], records[j]
            score = jaccard_similarity(left.tokens, right.tokens)
            if score >= threshold:
                results.append(
                    DuplicatePair(
                        left_index=i,
                        right_index=j,
                        left_id=left.record_id,
                        right_id=right.record_id,
                        similarity=score,
                        common_tokens=tuple(sorted(left.tokens & right.tokens)),
                    )
                )
    return results


def _candidate_pairs(records: Sequence[PreparedRecord]) -> set[tuple[int, int]]:
    """Generate all record pairs sharing at least one token via an inverted index."""
    postings: dict[str, list[int]] = defaultdict(list)
    for record in records:
        for token in record.tokens:
            postings[token].append(record.index)

    candidates: set[tuple[int, int]] = set()
    for indices in postings.values():
        for pos, left in enumerate(indices):
            for right in indices[pos + 1 :]:
                candidates.add((left, right) if left < right else (right, left))
    return candidates


def optimized_pairs(
    records: Sequence[PreparedRecord], threshold: float = 0.8
) -> list[DuplicatePair]:
    """Exact candidate filtering followed by the same Jaccard verification."""
    _validate_threshold(threshold)
    results: list[DuplicatePair] = []
    for i, j in sorted(_candidate_pairs(records)):
        left, right = records[i], records[j]
        score = jaccard_similarity(left.tokens, right.tokens)
        if score >= threshold:
            results.append(
                DuplicatePair(
                    left_index=i,
                    right_index=j,
                    left_id=left.record_id,
                    right_id=right.record_id,
                    similarity=score,
                    common_tokens=tuple(sorted(left.tokens & right.tokens)),
                )
            )
    return results


def detect_duplicates(
    records: Sequence[Mapping[str, object]],
    threshold: float = 0.8,
    method: str = "optimized",
    content_field: str = "content",
    id_field: str = "id",
    title_field: str = "title",
) -> tuple[list[PreparedRecord], list[DuplicatePair]]:
    """Public entry point. Returns prepared rows and detected duplicate pairs."""
    prepared = prepare_records(records, content_field, id_field, title_field)
    if method == "optimized":
        pairs = optimized_pairs(prepared, threshold)
    elif method in {"brute_force", "brute-force", "reference"}:
        pairs = brute_force_pairs(prepared, threshold)
    else:
        raise ValueError("method chỉ nhận 'optimized' hoặc 'brute_force'.")
    return prepared, pairs


class UnionFind:
    def __init__(self, size: int) -> None:
        self.parent = list(range(size))
        self.rank = [0] * size

    def find(self, item: int) -> int:
        if self.parent[item] != item:
            self.parent[item] = self.find(self.parent[item])
        return self.parent[item]

    def union(self, left: int, right: int) -> None:
        root_left, root_right = self.find(left), self.find(right)
        if root_left == root_right:
            return
        if self.rank[root_left] < self.rank[root_right]:
            root_left, root_right = root_right, root_left
        self.parent[root_right] = root_left
        if self.rank[root_left] == self.rank[root_right]:
            self.rank[root_left] += 1


def build_duplicate_groups(
    pairs: Sequence[DuplicatePair], record_count: int
) -> list[list[int]]:
    """Return connected components of the duplicate graph (transitive grouping)."""
    union_find = UnionFind(record_count)
    for pair in pairs:
        union_find.union(pair.left_index, pair.right_index)

    components: dict[int, list[int]] = defaultdict(list)
    for index in range(record_count):
        components[union_find.find(index)].append(index)
    groups = [sorted(group) for group in components.values() if len(group) > 1]
    return sorted(groups, key=lambda group: group[0])
