"""DupDetect: duplicate-document detection and experiment toolkit."""

from .core import (
    DuplicatePair,
    PreparedRecord,
    build_duplicate_groups,
    detect_duplicates,
    jaccard_similarity,
    normalize_text,
    optimized_pairs,
    brute_force_pairs,
    prepare_records,
)

__all__ = [
    "DuplicatePair",
    "PreparedRecord",
    "build_duplicate_groups",
    "detect_duplicates",
    "jaccard_similarity",
    "normalize_text",
    "optimized_pairs",
    "brute_force_pairs",
    "prepare_records",
]
