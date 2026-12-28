# Algorithm Design — DupDetect (Member 2 Core Algorithm Module)

## 1. Overview

This module implements a pure-Python (3.11+ standard library only) duplicate detection engine supporting two complementary workflows:

1. **Text Workflow:** Documents → Shingling → MinHash → LSH Candidate Generation → Exact Jaccard Verification → DSU Clustering → Duplicate Groups.
2. **Structured Record Workflow:** Records → Blocking (Exact / Key-Based / Sorted Neighborhood) → String Similarity Verification (Levenshtein / Jaro-Winkler) → DSU Clustering → Duplicate Groups.

An exhaustive $O(n^2)$ brute-force baseline (`detect_duplicates_brute_force`) is also provided for correctness and recall evaluation.

---

## 2. Shingling (`src/algorithms/shingling.py`)

### Mathematical Basis
A document $d$ is transformed into a set of contiguous $k$-grams (shingles) $S_k(d)$ after Unicode NFC normalization, lowercasing, and whitespace collapsing. NFC normalization ensures Vietnamese diacritics encoded in composed (NFC) and decomposed (NFD) forms map to identical shingles.

### Pseudocode
```text
function character_shingles(text, k):
    s = collapse_whitespace(lowercase(NFC(text)))
    if len(s) == 0: return {}
    if len(s) <= k: return {s}
    return { s[i : i + k] for i in 0 .. len(s) - k }

function word_shingles(text, k):
    s = collapse_whitespace(lowercase(NFC(text)))
    words = unicode_word_tokens(s)
    if len(words) == 0: return {}
    if len(words) <= k: return { join(words, " ") }
    return { join(words[i : i + k], " ") for i in 0 .. len(words) - k }
```

### Edge Cases
- Empty / whitespace-only strings return `set()`.
- Short strings (`0 < len <= k`) return a singleton set rather than disappearing.
- `k < 1` raises `ValueError`.

---

## 3. MinHash & Jaccard Similarity (`src/algorithms/minhash.py`)

### Mathematical Basis
For finite sets $A, B$, exact Jaccard similarity is:

$$J(A, B) = \frac{|A \cap B|}{|A \cup B|}$$

with the convention $J(\emptyset, \emptyset) = 1.0$ and $J(\emptyset, S) = 0.0$ for $S \neq \emptyset$.

For a uniformly random permutation $h$ over the universe:

$$P(\min h(A) = \min h(B)) = J(A, B)$$

We approximate $m$ independent permutations using a universal linear hash family over the Mersenne prime field $\mathbb{F}_p$ with $p = 2^{61} - 1$:

$$h_i(x) = (a_i \cdot x + b_i) \bmod p, \quad a_i \in [1, p-1], \; b_i \in [0, p-1]$$

Each string shingle is mapped deterministically to an integer via 64-bit BLAKE2b before linear hashing, avoiding Python's per-process `PYTHONHASHSEED` randomization.

### Variance and Error
The estimator $\hat{J}(A, B)$ over $m$ independent hash functions is unbiased with variance:

$$\operatorname{Var}(\hat{J}) = \frac{J(A, B)(1 - J(A, B))}{m}$$

The worst-case standard error is $\frac{1}{2\sqrt{m}}$ ($\approx 0.0442$ for $m = 128$).

### Empty-Set Convention
Empty sets return the sentinel signature `[p, ..., p]`. Because every valid hash output lies in $[0, p - 1]$, `estimate_jaccard` and `exact_jaccard` are 100% consistent on all empty-set combinations.

---

## 4. Locality-Sensitive Hashing (`src/algorithms/lsh.py`)

### Candidate Probability
Each signature of length $m$ is partitioned into $b$ bands of $r = m / b$ rows. Two documents become a candidate pair if they agree in all $r$ rows of at least one band. For true Jaccard similarity $s$:

$$P(\text{candidate}) = 1 - (1 - s^r)^b$$

The S-curve inflection point is approximately:

$$t \approx \left(\frac{1}{b}\right)^{1/r}$$

### Recall vs. Precision Trade-off
For fixed signature length $m = b \cdot r$:
- **More bands (larger $b$, smaller $r$):** lowers $t$ → higher recall, more false-positive candidates.
- **Fewer bands (smaller $b$, larger $r$):** raises $t$ → higher precision, higher risk of missing near-duplicates.

### Limitations
LSH is probabilistic and does not guarantee 100% recall for every pair above `threshold`. Exact similarity verification is always executed on generated candidate pairs before clustering.

---

## 5. Levenshtein Distance (`src/algorithms/levenshtein.py`)

### Algorithm
Dynamic programming computes the minimum number of single-character insertions, deletions, and substitutions to transform string $a$ into string $b$. Using two rolling rows (with $|b| \le |a|$), space complexity is reduced from $O(mn)$ to $O(\min(m, n))$.

Normalized similarity:

$$\operatorname{sim}_{\text{lev}}(a, b) = 1 - \frac{\operatorname{lev}(a, b)}{\max(|a|, |b|)}$$

Returns `1.0` when both strings are empty. Operates directly on Python Unicode code points.

---

## 6. Jaro-Winkler Similarity (`src/algorithms/jaro_winkler.py`)

### Mathematical Definition
Two characters $a[i]$ and $b[j]$ match if $a[i] = b[j]$ and:

$$|i - j| \le \max\left(0, \left\lfloor \frac{\max(|a|, |b|)}{2} \right\rfloor - 1\right)$$

With $m$ matches and $t$ half-transpositions:

$$J(a, b) = \frac{1}{3}\left(\frac{m}{|a|} + \frac{m}{|b|} + \frac{m - t}{m}\right) \quad (m > 0)$$

$$JW(a, b) = J(a, b) + \ell \cdot p \cdot (1 - J(a, b))$$

where $\ell \in [0, \text{max\_prefix}]$ is the common prefix length (default `max_prefix=4`) and $p$ is the scaling factor (default `0.1`, constrained to $0 \le p \le 1 / \text{max\_prefix}$ so scores stay in $[0, 1]$).

---

## 7. Blocking (`src/algorithms/blocking.py`)

Implemented strategies:
- **`exact_blocking(records, key)`:** groups records sharing the exact normalized value of `key`. Missing, `None`, and whitespace-only values are skipped.
- **`key_based_blocking(records, key_fn)`:** groups records by a caller-supplied key extractor function.
- **`sorted_neighborhood_blocking(records, key, window_size=3)`:** sorts records lexicographically by normalized key and emits pairs within a sliding window of width `window_size`, capturing near-key typos with $O(n \log n + n \cdot w)$ time.

### Trade-off
Strict blocking maximizes speed but risks missing duplicates whose blocking key differs by a typo (false negatives). Wider windows or looser keys increase recall at the cost of more candidate pairs.

---

## 8. Disjoint Set Union (`src/algorithms/dsu.py`)

Maintains connected components over node indices `0 .. n - 1` using:
- **Iterative path compression** in `find(x)` (avoids Python recursion limits).
- **Union by rank** in `union(a, b)`.
- **`get_components()`** returning deterministically sorted components (including isolated singletons).

Transitive relations such as `(0, 1)` and `(1, 2)` automatically merge into `[0, 1, 2]`.

---

## 9. Duplicate Detection Pipeline (`src/algorithms/pipeline.py`)

### Output Schema
```json
{
  "duplicate_groups": [
    {
      "group_id": 1,
      "records": [0, 1, 2],
      "similarity": 0.87
    }
  ],
  "total_records": 3,
  "duplicate_count": 3,
  "candidate_pairs": 2
}
```

- **`duplicate_count`:** total number of record indices belonging to duplicate groups of size $\ge 2$ (`sum(len(g["records"]) for g in duplicate_groups)`).
- **`similarity`:** arithmetic mean of exact similarity scores across all verified duplicate pairs `(i, j)` within that group whose score $\ge$ `threshold`, rounded to 4 decimal places.
- **`candidate_pairs`:** count of candidate pairs produced *before* exact similarity verification.
