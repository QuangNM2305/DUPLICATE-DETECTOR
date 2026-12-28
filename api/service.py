"""Application service orchestrating core algorithms for FastAPI endpoints."""

from dataclasses import dataclass

from core.bloom_filter import BloomFilter
from core.simhash import (
    hamming_distance,
    simhash_cosine_estimate,
    simhash_signature,
)
from core.text_utils import jaccard_similarity, normalize_vietnamese, shingle_text
from core.winnowing import compare_code_sources
from src.algorithms import detect_duplicates
from src.algorithms.minhash import estimate_jaccard, minhash
from api.schemas import (
    BloomCheckResponse,
    ClusterInfo,
    ClusterResponse,
    CodeCompareRequest,
    CodeCompareResponse,
    CompareResponse,
    DocumentInput,
    QuerySimilarRequest,
    QuerySimilarResponse,
    RecordInput,
    SimilarMatch,
    SimilarityMethod,
    UploadResponse,
)


@dataclass
class StoredDoc:
    doc_id: str
    raw_text: str
    normalized_text: str
    shingles: set[str]


class DupDetectService:
    """In-memory service facade backed by real BloomFilter, MinHash, SimHash, and Winnowing."""

    def __init__(self) -> None:
        self._docs: dict[str, StoredDoc] = {}
        self._bloom = BloomFilter.from_capacity(expected_items=10_000, false_positive_rate=0.01)

    def clear(self) -> None:
        self._docs.clear()
        self._bloom.clear()

    def ingest_documents(self, docs: list[DocumentInput], shingle_k: int = 3) -> UploadResponse:
        sample: str | None = None
        needs_rebuild = any(doc.doc_id in self._docs for doc in docs)
        for doc in docs:
            norm = normalize_vietnamese(doc.content)
            if sample is None:
                sample = norm
            self._docs[doc.doc_id] = StoredDoc(
                doc_id=doc.doc_id,
                raw_text=doc.content,
                normalized_text=norm,
                shingles=shingle_text(doc.content, k=shingle_k),
            )
            if not needs_rebuild:
                self._bloom.add(norm)
        if needs_rebuild:
            self._bloom.clear()
            for stored in self._docs.values():
                self._bloom.add(stored.normalized_text)
        return UploadResponse(
            ingested_count=len(docs),
            total_documents=len(self._docs),
            sample_normalized=sample,
        )

    def ingest_records(self, records: list[RecordInput], shingle_k: int = 3) -> UploadResponse:
        docs = [
            DocumentInput(
                doc_id=rec.record_id,
                content=f"{rec.full_name} {rec.address} {rec.phone}".strip(),
                metadata={"type": "record"},
            )
            for rec in records
        ]
        return self.ingest_documents(docs, shingle_k=shingle_k)

    def query_similar(self, req: QuerySimilarRequest) -> QuerySimilarResponse:
        query_shingles = shingle_text(req.text, k=req.shingle_k)
        query_tokens = normalize_vietnamese(req.text).split()
        query_mh = (
            minhash(query_shingles, num_hashes=128, seed=42)
            if req.method == SimilarityMethod.MINHASH
            else []
        )
        query_sh = simhash_signature(query_tokens) if req.method == SimilarityMethod.SIMHASH else 0

        matches: list[SimilarMatch] = []
        for doc in self._docs.values():
            doc_shingles = shingle_text(doc.raw_text, k=req.shingle_k)
            if req.method == SimilarityMethod.MINHASH:
                doc_mh = minhash(doc_shingles, num_hashes=128, seed=42)
                score = estimate_jaccard(query_mh, doc_mh)
                exact = jaccard_similarity(query_shingles, doc_shingles)
                explanation = (
                    f"MinHash Jaccard est={score:.4f}, exact={exact:.4f} "
                    f"(m=128, |A∩B|={len(query_shingles & doc_shingles)})"
                )
            elif req.method == SimilarityMethod.SIMHASH:
                doc_tokens = doc.normalized_text.split()
                doc_sh = simhash_signature(doc_tokens)
                dist = hamming_distance(query_sh, doc_sh)
                score = simhash_cosine_estimate(query_sh, doc_sh)
                explanation = f"SimHash 64-bit cosine≈{score:.4f} (Hamming distance={dist}/64)"
            else:
                score = jaccard_similarity(query_shingles, doc_shingles)
                explanation = (
                    f"Exact Jaccard={score:.4f} "
                    f"(|A∩B|={len(query_shingles & doc_shingles)}, "
                    f"|A∪B|={len(query_shingles | doc_shingles)})"
                )

            if score >= req.threshold:
                matches.append(
                    SimilarMatch(
                        doc_id=doc.doc_id,
                        score=round(score, 4),
                        explanation=explanation,
                    )
                )
        matches.sort(key=lambda m: m.score, reverse=True)
        return QuerySimilarResponse(
            method=req.method,
            threshold=req.threshold,
            candidate_count=len(self._docs),
            matches=matches[: req.top_k],
        )

    def cluster_documents(self, threshold: float, shingle_k: int) -> ClusterResponse:
        doc_list = list(self._docs.values())
        n = len(doc_list)
        if n == 0:
            return ClusterResponse(total_documents=0, total_clusters=0, clusters=[])

        shingle_cache = [shingle_text(d.raw_text, k=shingle_k) for d in doc_list]
        result = detect_duplicates(
            records=[d.normalized_text for d in doc_list],
            threshold=threshold,
            num_hashes=128,
            bands=16,
            seed=42,
            shingle_k=shingle_k,
        )

        groups: list[list[int]] = []
        seen_indices: set[int] = set()
        for grp in result["duplicate_groups"]:
            members = grp["records"]
            groups.append(members)
            seen_indices.update(members)
        for i in range(n):
            if i not in seen_indices:
                groups.append([i])

        clusters_out: list[ClusterInfo] = []
        for idx, group in enumerate(groups):
            doc_ids = [doc_list[i].doc_id for i in group]
            min_sim = 1.0
            min_pair: tuple[str, str] | None = None
            if len(group) > 1:
                for a_pos in range(len(group)):
                    for b_pos in range(a_pos + 1, len(group)):
                        i, j = group[a_pos], group[b_pos]
                        sim = jaccard_similarity(shingle_cache[i], shingle_cache[j])
                        if min_pair is None or sim < min_sim:
                            min_sim = sim
                            min_pair = (doc_list[i].doc_id, doc_list[j].doc_id)
            clusters_out.append(
                ClusterInfo(
                    cluster_id=idx,
                    doc_ids=doc_ids,
                    representative_doc_id=doc_ids[0],
                    min_pair_similarity=round(min_sim, 4),
                    min_pair=min_pair,
                )
            )
        return ClusterResponse(
            total_documents=n,
            total_clusters=len(clusters_out),
            clusters=clusters_out,
        )

    def bloom_check(self, item: str) -> BloomCheckResponse:
        norm = normalize_vietnamese(item)
        present = self._bloom.contains(norm)
        fp_rate = self._bloom.theoretical_fp_rate()
        verdict = "probably present" if present else "definitely absent"
        return BloomCheckResponse(
            item=item,
            normalized_item=norm,
            probably_present=present,
            theoretical_fp_rate=round(fp_rate, 6),
            bit_size=self._bloom.bit_size,
            num_hashes=self._bloom.num_hashes,
            item_count=self._bloom.item_count,
            explanation=(
                f"Bloom filter ({self._bloom.bit_size} bits, k={self._bloom.num_hashes}, "
                f"n={self._bloom.item_count}): {verdict}."
            ),
        )

    def compare_code(self, req: CodeCompareRequest) -> CodeCompareResponse:
        result = compare_code_sources(
            req.source_a,
            req.source_b,
            language=req.language.value,
            k_gram=req.k_gram,
            window_w=req.window_w,
        )
        return CodeCompareResponse(
            language=req.language,
            similarity=round(result.similarity, 4),
            matched_fingerprints=result.matched_fingerprints,
            explanation=(
                f"Winnowing ({req.language.value}, k={req.k_gram}, w={req.window_w}): "
                f"{result.matched_fingerprints} shared fingerprints "
                f"(|A|={result.total_fingerprints_a}, |B|={result.total_fingerprints_b})."
            ),
        )

    def compare_pair(self, doc_a_id: str, doc_b_id: str) -> CompareResponse:
        if doc_a_id not in self._docs or doc_b_id not in self._docs:
            missing = doc_a_id if doc_a_id not in self._docs else doc_b_id
            raise KeyError(f"Document '{missing}' not found.")
        doc_a = self._docs[doc_a_id]
        doc_b = self._docs[doc_b_id]
        score = jaccard_similarity(doc_a.shingles, doc_b.shingles)
        shared = sorted(doc_a.shingles & doc_b.shingles)
        return CompareResponse(
            doc_a_id=doc_a_id,
            doc_b_id=doc_b_id,
            jaccard_score=round(score, 4),
            shared_shingles=shared,
            doc_a_normalized=doc_a.normalized_text,
            doc_b_normalized=doc_b.normalized_text,
        )
