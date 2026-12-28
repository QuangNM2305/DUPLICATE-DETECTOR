"""N4 head-to-head comparison: Winnowing (core/winnowing.py) vs. JPlag v5.1.0."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import zipfile

from core.winnowing import compare_code_sources

SUB_DIR = Path("experiments/n4_submissions")
JPLAG_OUT = Path("experiments/n4_jplag_out.zip")
JPLAG_JAR = Path("experiments/tools/jplag.jar")


def _build_labeled_submissions() -> tuple[list[tuple[str, str, int]], dict[str, str]]:
    """Create 20 Python submissions (10 labeled pairs: 5 positive, 5 negative)."""
    if SUB_DIR.exists():
        shutil.rmtree(SUB_DIR)
    SUB_DIR.mkdir(parents=True, exist_ok=True)

    sources: dict[str, str] = {}
    labeled_pairs: list[tuple[str, str, int]] = []

    for i in range(5):
        s_a = f"sub_pos_{i}a"
        s_b = f"sub_pos_{i}b"
        code_a = (
            f"# Sum and filter {i}\n"
            f"def process_data_{i}(items, limit):\n"
            f"    total = 0\n"
            f"    count = 0\n"
            f"    for val in items:\n"
            f"        if val > limit + {i}:\n"
            f"            total += val * 2\n"
            f"            count += 1\n"
            f"    return total, count\n"
        )
        code_b = (
            f"def compute_values_{i}(arr, bound):\n"
            f"    # Renamed identifiers and comments\n"
            f"    acc = 0\n"
            f"    n = 0\n"
            f"    for x in arr:\n"
            f"        if x > bound + {i}:\n"
            f"            acc += x * 2\n"
            f"            n += 1\n"
            f"    return acc, n\n"
        )
        sources[s_a] = code_a
        sources[s_b] = code_b
        labeled_pairs.append((s_a, s_b, 1))

    distinct_algos = [
        ("neg_0a", "def fib(n):\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n"),
        ("neg_0b", "def gcd(a, b):\n    while b:\n        a, b = b, a % b\n    return a\n"),
        ("neg_1a", "def is_prime(n):\n    if n < 2:\n        return False\n    for d in range(2, int(n**0.5) + 1):\n        if n % d == 0:\n            return False\n    return True\n"),
        ("neg_1b", "def binary_search(arr, target):\n    lo, hi = 0, len(arr) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if arr[mid] == target:\n            return mid\n        elif arr[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n"),
        ("neg_2a", "def merge_sort(arr):\n    if len(arr) <= 1:\n        return arr\n    mid = len(arr) // 2\n    left = merge_sort(arr[:mid])\n    right = merge_sort(arr[mid:])\n    return left + right\n"),
        ("neg_2b", "def count_vowels(text):\n    vowels = set('aeiou')\n    return sum(1 for ch in text.lower() if ch in vowels)\n"),
        ("neg_3a", "def matrix_trace(mat):\n    return sum(mat[i][i] for i in range(len(mat)))\n"),
        ("neg_3b", "def reverse_words(sentence):\n    return ' '.join(reversed(sentence.split()))\n"),
        ("neg_4a", "def power_mod(base, exp, mod):\n    res = 1\n    while exp > 0:\n        if exp % 2 == 1:\n            res = (res * base) % mod\n        base = (base * base) % mod\n        exp //= 2\n    return res\n"),
        ("neg_4b", "def flatten_list(nested):\n    out = []\n    for sub in nested:\n        out.extend(sub)\n    return out\n"),
    ]
    for name, code in distinct_algos:
        sources[name] = code
    for i in range(5):
        labeled_pairs.append((f"neg_{i}a", f"neg_{i}b", 0))

    for name, code in sources.items():
        sub_folder = SUB_DIR / name
        sub_folder.mkdir(parents=True, exist_ok=True)
        (sub_folder / "main.py").write_text(code, encoding="utf-8")

    return labeled_pairs, sources


def _eval_metrics(preds: list[int], labels: list[int]) -> dict[str, float]:
    tp = sum(1 for p, y in zip(preds, labels) if p == 1 and y == 1)
    fp = sum(1 for p, y in zip(preds, labels) if p == 1 and y == 0)
    fn = sum(1 for p, y in zip(preds, labels) if p == 0 and y == 1)
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    f1 = (2 * prec * rec) / max(1e-12, prec + rec)
    return {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4)}


def main() -> None:
    labeled_pairs, sources = _build_labeled_submissions()
    if JPLAG_OUT.exists():
        JPLAG_OUT.unlink()

    subprocess.run(
        [
            "java",
            "-jar",
            str(JPLAG_JAR),
            "-l",
            "python3",
            "-r",
            str(JPLAG_OUT.with_suffix("")),
            str(SUB_DIR),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    jplag_scores: dict[tuple[str, str], float] = {}
    with zipfile.ZipFile(JPLAG_OUT, "r") as zf:
        for name in zf.namelist():
            if name.startswith("comparisons/") and name.endswith(".json"):
                data = json.loads(zf.read(name).decode("utf-8"))
                u = data["firstSubmissionId"]
                v = data["secondSubmissionId"]
                sim = float(data["similarities"].get("AVG", 0.0))
                jplag_scores[(u, v)] = sim
                jplag_scores[(v, u)] = sim

    labels = [y for _, _, y in labeled_pairs]
    win_preds = [
        1 if compare_code_sources(sources[u], sources[v], language="python", k_gram=5, window_w=4).similarity >= 0.5 else 0
        for u, v, _ in labeled_pairs
    ]
    jplag_preds = [
        1 if jplag_scores.get((u, v), 0.0) >= 0.5 else 0
        for u, v, _ in labeled_pairs
    ]

    result = {
        "winnowing": _eval_metrics(win_preds, labels),
        "jplag_v5_1_0": _eval_metrics(jplag_preds, labels),
    }
    out_path = Path("experiments/results/n4_jplag_comparison.json")
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
