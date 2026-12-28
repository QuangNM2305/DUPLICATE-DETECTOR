"""Pydantic schemas for DupDetect REST API (F1-F6, R6)."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class SimilarityMethod(str, Enum):
    MINHASH = "minhash"
    SIMHASH = "simhash"
    EXACT_JACCARD = "exact_jaccard"


class CodeLanguage(str, Enum):
    PYTHON = "python"
    CPP = "cpp"
    C = "c"


class ErrorResponse(BaseModel):
    error_code: str
    message: str
    detail: Optional[str] = None


# --- F1: Upload & Normalization ---
class DocumentInput(BaseModel):
    doc_id: str = Field(..., min_length=1, max_length=128)
    content: str = Field(..., min_length=1)
    metadata: dict[str, str] = Field(default_factory=dict)


class RecordInput(BaseModel):
    record_id: str = Field(..., min_length=1, max_length=128)
    full_name: str = Field(..., min_length=1)
    address: str = ""
    phone: str = ""


class UploadResponse(BaseModel):
    ingested_count: int
    total_documents: int
    sample_normalized: Optional[str] = None


# --- F2: Similarity Query ---
class QuerySimilarRequest(BaseModel):
    text: str = Field(..., min_length=1)
    threshold: float = Field(default=0.8, ge=0.0, le=1.0)
    method: SimilarityMethod = SimilarityMethod.MINHASH
    shingle_k: int = Field(default=3, ge=1, le=10)
    top_k: int = Field(default=10, ge=1, le=100)


class SimilarMatch(BaseModel):
    doc_id: str
    score: float
    explanation: str


class QuerySimilarResponse(BaseModel):
    method: SimilarityMethod
    threshold: float
    candidate_count: int
    matches: list[SimilarMatch]


# --- F3: Clustering & Representative Record ---
class ClusterRequest(BaseModel):
    threshold: float = Field(default=0.8, ge=0.0, le=1.0)
    shingle_k: int = Field(default=3, ge=1, le=10)


class ClusterInfo(BaseModel):
    cluster_id: int
    doc_ids: list[str]
    representative_doc_id: str
    min_pair_similarity: float
    min_pair: Optional[tuple[str, str]] = None


class ClusterResponse(BaseModel):
    total_documents: int
    total_clusters: int
    clusters: list[ClusterInfo]


# --- F4: Bloom Filter Membership Check ---
class BloomCheckRequest(BaseModel):
    item: str = Field(..., min_length=1)


class BloomCheckResponse(BaseModel):
    item: str
    normalized_item: str
    probably_present: bool
    theoretical_fp_rate: float
    bit_size: int = 0
    num_hashes: int = 0
    item_count: int = 0
    explanation: str


# --- F5: Source Code Plagiarism (Winnowing) ---
class CodeCompareRequest(BaseModel):
    language: CodeLanguage
    source_a: str = Field(..., min_length=1)
    source_b: str = Field(..., min_length=1)
    k_gram: int = Field(default=5, ge=2, le=20)
    window_w: int = Field(default=4, ge=1, le=20)

    @field_validator("source_a", "source_b")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Source code must not be blank.")
        return value


class CodeCompareResponse(BaseModel):
    language: CodeLanguage
    similarity: float
    matched_fingerprints: int
    explanation: str


# --- F6: Side-by-Side Comparison ---
class CompareResponse(BaseModel):
    doc_a_id: str
    doc_b_id: str
    jaccard_score: float
    shared_shingles: list[str]
    doc_a_normalized: str
    doc_b_normalized: str
