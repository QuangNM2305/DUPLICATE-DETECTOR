# Optimization Report (R8) — DupDetect

## 1. Experimental Environment

- **OS:** Windows
- **Python:** 3.12.4 (`.venv`)
- **Profiling tools:** `time.perf_counter`, `cProfile` (`pstats`), `tracemalloc`
- **Synthetic generator seed:** `42` (`duplicate_ratio = 0.2`)
- **Result artifacts:**
  - `experiments/results/minhash_benchmark.json`
  - `experiments/results/similarity_benchmark.json`
  - `experiments/results/pipeline_benchmark.json`

All numbers below are **actual measured outputs** from this environment.

---

## 2. Bottleneck Profiling (`cProfile`)

Profiling `detect_duplicates` at `n = 500` (`num_hashes = 128`, `bands = 16`):

- Total traced time: **21.148 s** (1,194,018 function calls)
- **`src/algorithms/minhash.py:minhash`**: **20.850 s cumulative (98.6% of total time)**
  - Inner linear-hash loop: **19.612 s** self time
  - `generate_hash_coefficients` (called 500 times): **0.955 s** cumulative (`random.randint` called 128,000 times)

**Root causes identified:**
1. Repeated RNG seeding and coefficient generation once per document instead of once per batch.
2. Repeated UTF-8 encoding and BLAKE2b hashing of identical shingles across documents.
3. Heavy memory footprint from storing signatures as Python `list[int]` (boxed integer objects + pointers, ~36 bytes/element) and LSH bucket keys as tuples of Python ints.

---

## 3. Applied Optimizations (`src/optimization/optimized.py`)

1. **Batch coefficient generation:** compute `(a_coeffs, b_coeffs)` once per batch.
2. **Shingle hash memoization:** cache `_stable_shingle_hash(shingle)` across the entire corpus in a `dict[str, int]`.
3. **Exact Mersenne prime folding:** replace `% (2^61 - 1)` with exact bitwise reduction `(v & prime) + (v >> 61)` with a single conditional subtraction.
4. **Compact signature storage:** store signatures in `array('Q')` (8 bytes/element unsigned 64-bit integer) instead of `list[int]`.
5. **Compact LSH bucket keys:** slice `sig[start:end].tobytes()` into `bytes` keys instead of allocating tuples of boxed ints.

All optimizations preserve **exact bit-for-bit output equivalence** with the baseline (verified in `tests/unit/test_optimization.py`).

---

## 4. Measured Results

### A. MinHash Memory Usage (with `tracemalloc`, `num_hashes = 128`)

| Dataset size | Baseline (`list[int]`) | Optimized (`array('Q')`) | Memory reduction |
| --- | --- | --- | --- |
| `n = 100` | 567.3 KiB | 157.3 KiB | **3.61× smaller (−72.3%)** |
| `n = 500` | 2,792.2 KiB | 619.2 KiB | **4.51× smaller (−77.8%)** |
| `n = 1000` | 5,573.7 KiB | 1,177.4 KiB | **4.73× smaller (−78.9%)** |

### B. MinHash Wall Time (without `tracemalloc`, `n = 200`, `num_hashes = 128`)

| Implementation | Wall time | Speedup |
| --- | --- | --- |
| Baseline `minhash` | 0.4510 s | 1.00× |
| Optimized `minhash_batch_optimized` | **0.2925 s** | **1.54× (−35.1%)** |

> **Important profiling finding:** When `tracemalloc` ran *simultaneously* with `time.perf_counter()` inside the benchmark script, `opt` measured ~0.64×–0.75× because `tracemalloc`'s per-allocation hook amplified short-lived intermediate integer allocations from bitwise folding (`v`, `v & p`, `v >> 61`, `h`). Measuring wall time and peak memory in separate passes yields the true production speedup (**1.54×**).

### C. String Similarity (2,000 synthetic pairs)

| Algorithm | Elapsed time | Peak memory |
| --- | --- | --- |
| `normalized_levenshtein` | 1.6372 s | 63.8 KiB |
| `jaro_winkler` | **0.2568 s** | **63.1 KiB** |

### D. End-to-End Pipeline (`pipeline_benchmark.json`)

| `n` | Brute-force | Baseline LSH | Optimized LSH | Blocking + JW | Candidate pairs (BF vs. LSH) | Group match vs. BF |
| --- | --- | --- | --- | --- | --- | --- |
| 100 | 0.0230 s | 4.0920 s (1,331.5 KiB) | 5.8474 s* (904.0 KiB) | 0.1735 s | 4,950 vs. **31** (−99.37%) | Exact match |
| 500 | 0.8007 s | 21.1647 s (6,419.3 KiB) | 27.3857 s* (4,153.7 KiB) | 0.8071 s | 124,750 vs. **400** (−99.68%) | Exact match |
| 1000 | skipped | 43.5855 s (12,938.3 KiB) | 54.8823 s* (8,458.8 KiB) | 1.5748 s | — vs. **1,434** | — |

*\*Measured with `tracemalloc` active simultaneously (see Section 4B).*

---

## 5. Trade-offs & Future Work

- **No C++/Rust/Numba added yet:** pure Python keeps zero external runtime dependencies and full portability. If scaling to `n >= 50,000` documents becomes a requirement, vectorizing MinHash matrix multiplication in NumPy or moving the inner hash loop to Cython/Rust would yield the largest further speedup.
- **Separate profiling passes:** `profile_callable` can be called once for timing and once with `tracemalloc` when evaluating micro-optimizations.
