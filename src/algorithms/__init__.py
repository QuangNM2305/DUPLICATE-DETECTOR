"""Core algorithms for the DupDetect duplicate detection system."""

from src.algorithms.blocking import (
    exact_blocking,
    generate_blocking_pairs,
    key_based_blocking,
    sorted_neighborhood_blocking,
)
from src.algorithms.dsu import DSU
from src.algorithms.jaro_winkler import jaro_similarity, jaro_winkler
from src.algorithms.levenshtein import levenshtein, normalized_levenshtein
from src.algorithms.lsh import approximate_threshold, candidate_probability, lsh
from src.algorithms.minhash import (
    EMPTY_SIGNATURE_VALUE,
    MERSENNE_PRIME,
    estimate_jaccard,
    exact_jaccard,
    generate_hash_coefficients,
    minhash,
)
from src.algorithms.pipeline import (
    detect_duplicates,
    detect_duplicates_brute_force,
    detect_structured_duplicates,
)
from src.algorithms.shingling import character_shingles, word_shingles
from src.algorithms.similarity import (
    SUPPORTED_METHODS,
    compute_group_similarity,
    compute_text_similarity,
    verify_candidate_pairs,
)

__all__ = [
    "DSU",
    "EMPTY_SIGNATURE_VALUE",
    "MERSENNE_PRIME",
    "SUPPORTED_METHODS",
    "approximate_threshold",
    "candidate_probability",
    "character_shingles",
    "compute_group_similarity",
    "compute_text_similarity",
    "detect_duplicates",
    "detect_duplicates_brute_force",
    "detect_structured_duplicates",
    "estimate_jaccard",
    "exact_blocking",
    "exact_jaccard",
    "generate_blocking_pairs",
    "generate_hash_coefficients",
    "jaro_similarity",
    "jaro_winkler",
    "key_based_blocking",
    "levenshtein",
    "lsh",
    "minhash",
    "normalized_levenshtein",
    "sorted_neighborhood_blocking",
    "verify_candidate_pairs",
    "word_shingles",
]
