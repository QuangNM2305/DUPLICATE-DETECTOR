"""Performance profiling and optimized implementations for R8."""

from src.optimization.optimized import (
    detect_duplicates_optimized,
    lsh_optimized,
    minhash_batch_optimized,
)
from src.optimization.profiler import (
    ProfileResult,
    format_cprofile_stats,
    generate_synthetic_documents,
    generate_synthetic_records,
    profile_callable,
)

__all__ = [
    "ProfileResult",
    "detect_duplicates_optimized",
    "format_cprofile_stats",
    "generate_synthetic_documents",
    "generate_synthetic_records",
    "lsh_optimized",
    "minhash_batch_optimized",
    "profile_callable",
]
