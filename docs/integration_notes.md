# Integration Notes — Member 3 (Backend / FastAPI)

This document explains how Member 3 can import and call the Member 2 duplicate detection module directly from Python (FastAPI/Flask) with zero third-party runtime dependencies.

## 1. Module Imports

Ensure the repository root (or `member_2_algorithm_module/`) is on `PYTHONPATH`.

```python
from src.algorithms import (
    detect_duplicates,
    detect_duplicates_brute_force,
    detect_structured_duplicates,
)
from src.optimization import detect_duplicates_optimized
```

## 2. Text Duplicate Detection API

### Standard Pipeline (MinHash + LSH + DSU)
```python
result = detect_duplicates(
    records=[
        "Hệ thống phát hiện tài liệu trùng lặp",
        "Hệ thống phát hiện tài liệu trùng lặp!",
        "Tài liệu hoàn toàn khác biệt",
    ],
    threshold=0.8,
    num_hashes=128,
    bands=16,
    seed=42,
    shingle_k=3,
)
```

### Memory-Optimized Pipeline (drop-in replacement)
Accepts the exact same arguments and returns the exact same dictionary schema, using compact `array('Q')` signatures and shared shingle hash memoization:
```python
result = detect_duplicates_optimized(
    records=documents,
    threshold=0.8,
    num_hashes=128,
    bands=16,
    seed=42,
)
```

### Exact Brute-Force Baseline (recommended for small datasets / QA)
```python
result = detect_duplicates_brute_force(
    records=documents,
    threshold=0.8,
    shingle_k=3,
)
```

## 3. Structured Record Pipeline (Blocking + Similarity + DSU)

```python
result = detect_structured_duplicates(
    records=[
        {"city": "Hanoi", "name": "Nguyễn Văn An"},
        {"city": "hanoi", "name": "Nguyễn Văn Anh"},
        {"city": "HCMC", "name": "Trần Thị Bình"},
    ],
    blocking_key="city",
    compare_field="name",
    threshold=0.9,
    method="jaro_winkler",  # or "levenshtein", "jaccard", "word_jaccard"
    window_size=None,       # set int >= 2 to use sorted neighborhood blocking
)
```

## 4. Return Schema

Every pipeline returns a JSON-serializable `dict`:

```json
{
  "duplicate_groups": [
    {
      "group_id": 1,
      "records": [0, 1],
      "similarity": 0.9611
    }
  ],
  "total_records": 3,
  "duplicate_count": 2,
  "candidate_pairs": 1
}
```

- `group_id`: 1-based integer ID.
- `records`: sorted list of original input indices belonging to the cluster (size $\ge 2$).
- `similarity`: mean exact similarity across all verified pairs inside the group (rounded to 4 decimals).
- `duplicate_count`: total number of records across all duplicate groups.
- `candidate_pairs`: number of candidate pairs checked before exact similarity verification.

## 5. Error Handling

Invalid inputs raise standard Python exceptions that map cleanly to HTTP `400`/`422`:
- `ValueError`: invalid `threshold` (outside `[0, 1]`), `num_hashes < 1`, `bands < 1`, `num_hashes % bands != 0`, unknown similarity `method`, or `window_size < 1`.
