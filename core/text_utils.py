"""Vietnamese text normalization and k-shingling utilities."""

import re
import unicodedata


def normalize_vietnamese(text: str) -> str:
    """Normalize Vietnamese text to NFC, lowercase, and collapse whitespace."""
    if not text:
        return ""
    nfc_text = unicodedata.normalize("NFC", text).lower()
    cleaned = re.sub(r"[^\w\s]", " ", nfc_text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", cleaned).strip()


def shingle_text(text: str, k: int = 3) -> set[str]:
    """Generate character k-shingles from normalized text."""
    if k <= 0:
        raise ValueError("Shingle size k must be a positive integer.")
    normalized = normalize_vietnamese(text)
    if not normalized:
        return set()
    if len(normalized) < k:
        return {normalized}
    return {normalized[i : i + k] for i in range(len(normalized) - k + 1)}


def jaccard_similarity(set_a: set[str], set_b: set[str]) -> float:
    """Compute exact Jaccard similarity J(A, B) = |A ∩ B| / |A ∪ B|."""
    if not set_a and not set_b:
        return 1.0
    union_size = len(set_a | set_b)
    if union_size == 0:
        return 0.0
    return len(set_a & set_b) / union_size
