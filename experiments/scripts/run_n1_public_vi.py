"""N1 verification on public Vietnamese Wikipedia corpus (wikimedia/wikipedia 20231101.vi)."""

from __future__ import annotations

import json
from pathlib import Path
import time

from datasets import load_dataset

from core.text_utils import jaccard_similarity, shingle_text
from core.union_find import UnionFind
from experiments.scripts.run_n1_n2_n4 import _lsh_candidates_from_sigs, _vectorized_minhash_batch
import numpy as np


def main() -> None:
    n_public = 10_000
    n_planted = 200
    t0 = time.perf_counter()

    ds = load_dataset("wikimedia/wikipedia", "20231101.vi", split="train", streaming=True)
    texts: list[str] = []
    for row in ds:
        txt = str(row.get("text", "")).strip()
        if len(txt) >= 100:
            texts.append(txt[:600])
        if len(texts) >= n_public:
            break

    # Plant controlled near-duplicates from real Vietnamese articles
    planted_pairs: set[tuple[int, int]] = set()
    for i in range(n_planted):
        src_idx = i * (n_public // n_planted)
        words = texts[src_idx].split()
        mutated = " ".join(words[:-1] + ["bổ_sung"]) if len(words) > 5 else texts[src_idx]
        new_idx = len(texts)
        texts.append(mutated)
        planted_pairs.add((src_idx, new_idx))

    download_s = time.perf_counter() - t0

    t1 = time.perf_counter()
    shingle_sets = [shingle_text(t, k=3) for t in texts]
    token_arrays = [
        np.array([hash(s) & ((1 << 61) - 1) for s in sset], dtype=np.uint64)
        for sset in shingle_sets
    ]
    sigs = _vectorized_minhash_batch(token_arrays, num_hashes=100, seed=42)
    cands = _lsh_candidates_from_sigs(sigs, bands=25, rows=4)

    uf = UnionFind(len(texts))
    verified = 0
    tp = 0
    for u, v in cands:
        if jaccard_similarity(shingle_sets[u], shingle_sets[v]) >= 0.8:
            verified += 1
            uf.union(u, v)
            if (u, v) in planted_pairs:
                tp += 1

    cluster_s = time.perf_counter() - t1
    prec = tp / max(1, verified)
    rec = tp / len(planted_pairs)

    result = {
        "source": "wikimedia/wikipedia (20231101.vi)",
        "license": "CC BY-SA 4.0",
        "n_public_articles": n_public,
        "n_planted_duplicates": n_planted,
        "download_seconds": round(download_s, 2),
        "cluster_seconds": round(cluster_s, 2),
        "candidate_pairs": len(cands),
        "verified_pairs": verified,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
    }
    out_path = Path("experiments/results/n1_public_vi.json")
    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
