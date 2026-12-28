"""Bản cài đặt tham chiếu của mô hình M1-M4."""
import unicodedata
from fractions import Fraction


def normalize(text: str) -> str:
    """Lặp đến điểm bất động nên luỹ đẳng."""
    while True:
        new = " ".join(unicodedata.normalize("NFC", text).casefold().split())
        if new == text:
            return new
        text = new


def shingles(text: str, k: int = 3) -> frozenset:
    words = normalize(text).split()
    if not words:
        return frozenset()
    return frozenset(tuple(words[i:i + k]) for i in range(max(1, len(words) - k + 1)))


def jdist(a: frozenset, b: frozenset) -> Fraction:
    union = a | b
    return Fraction(len(a ^ b), len(union)) if union else Fraction(0)


def clusters(docs: list, theta: Fraction, k: int = 3) -> list:
    """Thành phần liên thông của đồ thị gần trùng (Union-Find, so mọi cặp)."""
    sets = [shingles(d, k) for d in docs]
    parent = list(range(len(docs)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(docs)):
        for j in range(i):
            if jdist(sets[i], sets[j]) <= theta:
                parent[find(i)] = find(j)
    groups = {}
    for i in range(len(docs)):
        groups.setdefault(find(i), []).append(i)
    return list(groups.values())


def units(doc: str) -> dict:
    out = {}
    paragraphs = (p.strip() for p in doc.split("\n"))
    for i, p in enumerate(p for p in paragraphs if p):
        key = normalize(p)
        out[key] = min(out.get(key, (i, p)), (i, p))
    return out


def merge(a: dict, b: dict) -> dict:
    out = dict(a)
    for key, value in b.items():
        out[key] = min(out.get(key, value), value)
    return out


def render(u: dict) -> str:
    return "\n".join(p for _, _, p in sorted((i, key, p) for key, (i, p) in u.items()))
