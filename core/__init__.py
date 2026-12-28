"""Core algorithm package for DupDetect (Topic 06)."""

from core.bloom_filter import BloomFilter
from core.ppjoin import PPJoinStats, ppjoin, ppjoin_with_stats
from core.simhash import (
    exact_cosine_similarity,
    hamming_distance,
    simhash_cosine_estimate,
    simhash_signature,
    simhash_similarity,
)
from core.text_utils import jaccard_similarity, normalize_vietnamese, shingle_text
from core.union_find import UnionFind
from core.winnowing import (
    CodeComparisonResult,
    Fingerprint,
    compare_code_sources,
    normalize_code_tokens,
    winnowing_fingerprints,
)

__all__ = [
    "BloomFilter",
    "PPJoinStats",
    "ppjoin",
    "ppjoin_with_stats",
    "CodeComparisonResult",
    "Fingerprint",
    "UnionFind",
    "compare_code_sources",
    "exact_cosine_similarity",
    "hamming_distance",
    "jaccard_similarity",
    "normalize_code_tokens",
    "normalize_vietnamese",
    "shingle_text",
    "simhash_cosine_estimate",
    "simhash_signature",
    "simhash_similarity",
    "winnowing_fingerprints",
]
