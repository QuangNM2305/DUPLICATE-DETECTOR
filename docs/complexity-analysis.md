# Complexity Analysis — DupDetect Algorithms

Let:
- $n$ = number of documents/records
- $L$ = average string/document length
- $k$ = shingle size
- $|S|$ = average number of shingles per document
- $m$ = MinHash signature length (`num_hashes`)
- $b$ = number of LSH bands, $r = m / b$ = rows per band
- $w$ = sorted neighborhood window size
- $B_{\max}$ = maximum blocking bucket size
- $C$ = number of candidate pairs generated before verification
- $\alpha(n)$ = inverse Ackermann function ($\alpha(n) \le 4$ for all practical $n$)

## Summary Comparison Table

| Algorithm / Stage | Time Complexity | Space Complexity | Exact vs. Approximate | Notes |
| --- | --- | --- | --- | --- |
| `character_shingles` | $O(L \cdot k)$ | $O(L \cdot k)$ | Exact | Unicode NFC normalized |
| `word_shingles` | $O(L + W \cdot k)$ | $O(W \cdot k)$ | Exact | $W$ = word count |
| `exact_jaccard` | $O(|A| + |B|)$ | $O(1)$ aux | Exact | $J(\emptyset,\emptyset)=1.0$ |
| `minhash` (per doc) | $O(|S| \cdot m)$ | $O(|S| + m)$ | Approximate | Linear hash mod $2^{61}-1$ |
| `minhash_batch_optimized` | $O(n \cdot |S| \cdot m)$ | $O(U + n \cdot m \cdot 8\text{ B})$ | Approximate | $U$ = unique shingles cached; `array('Q')` |
| `estimate_jaccard` | $O(m)$ | $O(1)$ | Approximate | Std error $\le 1/(2\sqrt{m})$ |
| `lsh` (banding) | $O(n \cdot m + \sum |B_k|^2)$ | $O(n \cdot b + C)$ | Approximate | Sub-quadratic when buckets stay small |
| `levenshtein` | $O(m_s \cdot n_s)$ | $O(\min(m_s, n_s))$ | Exact | Rolling-row DP |
| `normalized_levenshtein` | $O(m_s \cdot n_s)$ | $O(\min(m_s, n_s))$ | Exact | Bounded in $[0, 1]$ |
| `jaro_winkler` | $O(m_s \cdot n_s)$ | $O(m_s + n_s)$ | Exact | Window-bounded matching |
| `exact_blocking` | $O(n)$ | $O(n)$ | Exact on key | Skips missing/`None` fields |
| `sorted_neighborhood_blocking` | $O(n \log n + n \cdot w)$ | $O(n \cdot w)$ | Approximate | Catches near-key typos |
| `DSU.find` / `DSU.union` | $O(\alpha(n))$ amortized | $O(n)$ | Exact | Iterative path compression + rank |
| `DSU.get_components` | $O(n \cdot \alpha(n))$ | $O(n)$ | Exact | Deterministic sorted output |
| Brute-force pipeline | $O(n^2 \cdot |S|)$ | $O(n \cdot |S| + C)$ | Exact (ground truth) | $C = n(n-1)/2$ pairs |
| MinHash + LSH pipeline | $O(n \cdot |S| \cdot m + C \cdot |S|)$ | $O(n \cdot (|S| + b) + C)$ | Approximate recall | Exact verification on $C$ pairs |
| Blocking + similarity pipeline | $O(n + C \cdot L^2)$ | $O(n + C)$ | Exact within blocks | $C \ll n^2$ when keys are selective |

## Practical Scaling Takeaway

- **Small corpora ($n \le 500$):** Brute-force Jaccard comparison over Python sets is fast because set intersections run in C and avoid MinHash's $O(n \cdot |S| \cdot m)$ signature overhead.
- **Large corpora ($n \gg 1000$):** Pairwise brute-force grows quadratically ($O(n^2)$), while LSH candidate generation grows nearly linearly in $n$ when bands/rows are tuned appropriately.
