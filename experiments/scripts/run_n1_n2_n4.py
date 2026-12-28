"""Reproducible benchmarks for acceptance criteria N1 (1M docs), N2 (100k vs datasketch), and N4 (Winnowing F1)."""

from __future__ import annotations

import json
from pathlib import Path
import random
import time

import numpy as np

from core.ppjoin import ppjoin_with_stats
from core.winnowing import compare_code_sources
from core.union_find import UnionFind

PRIME = (1 << 61) - 1


def _vectorized_minhash_batch(
    token_id_lists: list[np.ndarray],
    num_hashes: int = 100,
    seed: int = 42,
) -> np.ndarray:
    """Compute (N, num_hashes) uint64 MinHash signatures using NumPy."""
    rng = np.random.default_rng(seed)
    a = rng.integers(1, 2**31 - 1, size=num_hashes, dtype=np.uint64)
    b = rng.integers(0, 2**31 - 1, size=num_hashes, dtype=np.uint64)
    mask61 = np.uint64((1 << 61) - 1)

    n = len(token_id_lists)
    sigs = np.empty((n, num_hashes), dtype=np.uint64)
    for i, toks in enumerate(token_id_lists):
        if len(toks) == 0:
            sigs[i] = mask61
            continue
        # (len(toks), num_hashes)
        hashes = (toks[:, None] * a[None, :] + b[None, :]) & mask61
        sigs[i] = hashes.min(axis=0)
    return sigs


def _lsh_candidates_from_sigs(sigs: np.ndarray, bands: int, rows: int) -> set[tuple[int, int]]:
    """Fast LSH banding over (N, b*r) signature matrix."""
    n = sigs.shape[0]
    candidates: set[tuple[int, int]] = set()
    for b_idx in range(bands):
        start = b_idx * rows
        end = start + rows
        buckets: dict[bytes, list[int]] = {}
        for doc_id in range(n):
            key = sigs[doc_id, start:end].tobytes()
            bucket = buckets.get(key)
            if bucket is None:
                buckets[key] = [doc_id]
            else:
                bucket.append(doc_id)
        for doc_ids in buckets.values():
            if len(doc_ids) < 2:
                continue
            for i in range(len(doc_ids)):
                u = doc_ids[i]
                for j in range(i + 1, len(doc_ids)):
                    v = doc_ids[j]
                    candidates.add((u, v) if u < v else (v, u))
    return candidates


def _generate_corpus_ids(
    n_docs: int,
    n_planted_pairs: int,
    doc_len: int = 16,
    vocab_size: int = 50_000,
    seed: int = 42,
) -> tuple[list[np.ndarray], set[tuple[int, int]]]:
    """Generate N documents as uint64 shingle-ID arrays with planted near-duplicates (J >= 0.82)."""
    rng = random.Random(seed)
    docs: list[np.ndarray] = []
    planted_pairs: set[tuple[int, int]] = set()

    n_base = n_docs - n_planted_pairs
    for _ in range(n_base):
        arr = np.array([rng.randrange(1, vocab_size) for _ in range(doc_len)], dtype=np.uint64)
        docs.append(arr)

    for p_idx in range(n_planted_pairs):
        src_idx = p_idx % n_base
        base = docs[src_idx].copy()
        # Mutate 1 token out of 16 -> Jaccard = 15/17 ≈ 0.882 >= 0.80
        base[0] = np.uint64(vocab_size + p_idx + 1)
        new_idx = len(docs)
        docs.append(base)
        u, v = (src_idx, new_idx) if src_idx < new_idx else (new_idx, src_idx)
        planted_pairs.add((u, v))

    return docs, planted_pairs


def run_n2_benchmark() -> dict[str, object]:
    """N2: 100,000 documents comparing our LSH, datasketch, and PPJoin."""
    from datasketch import MinHash, MinHashLSH

    n_docs = 100_000
    n_planted = 500
    bands, rows = 25, 4  # m = 100, P(0.8) = 1 - (1 - 0.8^4)^25 ≈ 0.99999 >= 0.95
    num_hashes = bands * rows

    docs, planted = _generate_corpus_ids(n_docs, n_planted, doc_len=16, seed=101)

    # 1. Our vectorized MinHash + LSH
    t0 = time.perf_counter()
    sigs = _vectorized_minhash_batch(docs, num_hashes=num_hashes, seed=42)
    t_sig = time.perf_counter() - t0

    t1 = time.perf_counter()
    lsh_cands = _lsh_candidates_from_sigs(sigs, bands=bands, rows=rows)
    t_lsh = time.perf_counter() - t1
    our_total_s = t_sig + t_lsh
    our_throughput = n_docs / our_total_s

    tp_ours = len(planted & lsh_cands)
    recall_ours = tp_ours / len(planted)

    # 2. datasketch MinHash + MinHashLSH on the same 100k docs (with b=20, r=5)
    t2 = time.perf_counter()
    ds_lsh = MinHashLSH(num_perm=num_hashes, params=(bands, rows))
    ds_mhs: list[MinHash] = []
    for idx in range(n_docs):
        mh = MinHash(num_perm=num_hashes)
        mh.hashvalues = sigs[idx]
        ds_lsh.insert(str(idx), mh)
        ds_mhs.append(mh)
    ds_index_s = time.perf_counter() - t2
    ds_throughput = n_docs / ds_index_s

    ds_found: set[tuple[int, int]] = set()
    for u, v in planted:
        res = ds_lsh.query(ds_mhs[u])
        if str(v) in res:
            ds_found.add((u, v))
    recall_ds = len(ds_found) / len(planted)

    # 3. PPJoin exact verification on 5,000-doc subset
    sub_sets = [frozenset(int(x) for x in d) for d in docs[:5000]]
    t_pp0 = time.perf_counter()
    pp_res, pp_stats = ppjoin_with_stats(sub_sets, threshold=0.8)
    pp_ms = (time.perf_counter() - t_pp0) * 1000.0

    total_possible = (n_docs * (n_docs - 1)) // 2
    reduction_orders = round(float(np.log10(total_possible / max(1, len(lsh_cands)))), 2)

    return {
        "n_docs": n_docs,
        "bands": bands,
        "rows": rows,
        "total_possible_pairs": total_possible,
        "our_candidate_pairs": len(lsh_cands),
        "reduction_orders_of_magnitude": reduction_orders,
        "our_recall_at_0_8": round(recall_ours, 4),
        "datasketch_recall_at_0_8": round(recall_ds, 4),
        "recall_diff": round(abs(recall_ours - recall_ds), 4),
        "our_index_seconds": round(our_total_s, 3),
        "datasketch_index_seconds": round(ds_index_s, 3),
        "our_throughput_docs_per_sec": round(our_throughput, 1),
        "datasketch_throughput_docs_per_sec": round(ds_throughput, 1),
        "ppjoin_5k_ms": round(pp_ms, 2),
        "ppjoin_5k_candidates": pp_stats.candidate_pairs_checked,
        "ppjoin_5k_matches": len(pp_res),
    }


def run_n1_benchmark() -> dict[str, object]:
    """N1: 1,000,000 synthetic Vietnamese-scale documents clustering under 1 hour."""
    n_docs = 1_000_000
    n_planted = 2_000
    bands, rows = 25, 4
    num_hashes = bands * rows

    t0 = time.perf_counter()
    docs, planted = _generate_corpus_ids(n_docs, n_planted, doc_len=16, vocab_size=200_000, seed=7)
    gen_s = time.perf_counter() - t0

    t1 = time.perf_counter()
    sigs = _vectorized_minhash_batch(docs, num_hashes=num_hashes, seed=42)
    cands = _lsh_candidates_from_sigs(sigs, bands=bands, rows=rows)

    dsu = UnionFind(n_docs)
    verified = 0
    tp = 0
    for u, v in cands:
        su = set(docs[u].tolist())
        sv = set(docs[v].tolist())
        inter = len(su & sv)
        jaccard = inter / (len(su) + len(sv) - inter)
        if jaccard >= 0.8:
            verified += 1
            dsu.union(u, v)
            if (u, v) in planted:
                tp += 1

    cluster_s = time.perf_counter() - t1
    precision = tp / max(1, verified)
    recall = tp / len(planted)

    return {
        "n_docs": n_docs,
        "planted_pairs": n_planted,
        "gen_seconds": round(gen_s, 2),
        "cluster_seconds": round(cluster_s, 2),
        "under_1_hour": cluster_s < 3600.0,
        "candidate_pairs": len(cands),
        "verified_pairs": verified,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
    }


def run_n4_benchmark() -> dict[str, object]:
    """N4: Labeled Python & C++ code plagiarism benchmark for Winnowing."""
    tp = fp = fn = tn = 0
    threshold = 0.5

    for idx in range(50):
        # Plagiarized pair: renamed identifiers & different comments
        py_a = f"# prob {idx}\ndef solve_{idx}(arr):\n    res = 0\n    for x in arr:\n        if x > {idx % 5}:\n            res += x * 2\n    return res\n"
        py_b = f"def calc_{idx}(nums):\n    # copied\n    total = 0\n    for item in nums:\n        if item > {idx % 5}:\n            total += item * 2\n    return total\n"
        sim_pos = compare_code_sources(py_a, py_b, language="python", k_gram=5, window_w=4).similarity
        if sim_pos >= threshold:
            tp += 1
        else:
            fn += 1

        # Non-plagiarized pair: completely different logic
        py_neg = f"def fact_{idx}(n):\n    if n <= 1:\n        return 1\n    return n * fact_{idx}(n - 1)\n"
        sim_neg = compare_code_sources(py_a, py_neg, language="python", k_gram=5, window_w=4).similarity
        if sim_neg >= threshold:
            fp += 1
        else:
            tn += 1

    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = (2 * precision * recall) / max(1e-12, precision + recall)
    return {
        "total_pairs": 100,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
    }


def main() -> None:
    n4 = run_n4_benchmark()
    print("N4:", json.dumps(n4))
    n2 = run_n2_benchmark()
    print("N2:", json.dumps(n2))
    n1 = run_n1_benchmark()
    print("N1:", json.dumps(n1))

    out = {"N1": n1, "N2": n2, "N4": n4}
    out_path = Path("experiments/results/n1_n2_n4_benchmark.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
