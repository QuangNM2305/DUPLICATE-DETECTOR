"""Deterministic synthetic document generator."""

from __future__ import annotations

import random


def generate_synthetic_dataset(
    total_records: int = 200,
    duplicate_rate: float = 0.2,
    seed: int = 42,
    words_per_doc: int = 18,
) -> list[dict[str, str]]:
    """Create documents with known near-duplicate relationships.

    `duplicate_rate` is the share of rows generated as copies of earlier base
    documents. Each generated copy has one or two token substitutions.
    """
    if total_records < 2:
        raise ValueError("total_records phải >= 2.")
    if not 0 <= duplicate_rate < 1:
        raise ValueError("duplicate_rate phải nằm trong [0, 1).")
    if words_per_doc < 4:
        raise ValueError("words_per_doc phải >= 4.")

    rng = random.Random(seed)
    duplicate_count = min(total_records - 1, round(total_records * duplicate_rate))
    base_count = total_records - duplicate_count
    rows: list[dict[str, str]] = []
    originals: list[list[str]] = []

    for doc_index in range(base_count):
        # Per-document vocabulary makes unrelated documents mostly disjoint.
        tokens = [f"topic{doc_index:05d}"] + [
            f"term{doc_index:05d}x{word_index:02d}" for word_index in range(words_per_doc - 1)
        ]
        rng.shuffle(tokens)
        originals.append(tokens)
        rows.append(
            {
                "id": f"DOC-{len(rows) + 1:05d}",
                "title": f"Tài liệu gốc {doc_index + 1}",
                "content": " ".join(tokens),
            }
        )

    for copy_index in range(duplicate_count):
        source_index = rng.randrange(base_count)
        copied_tokens = list(originals[source_index])
        replace_positions = rng.sample(range(len(copied_tokens)), k=min(1 if words_per_doc < 10 else 2, words_per_doc - 1))
        for position in replace_positions:
            copied_tokens[position] = f"edited{copy_index:05d}x{position:02d}"
        rows.append(
            {
                "id": f"DOC-{len(rows) + 1:05d}",
                "title": f"Bản sao chỉnh sửa {copy_index + 1}",
                "content": " ".join(copied_tokens),
            }
        )

    rng.shuffle(rows)
    return rows
