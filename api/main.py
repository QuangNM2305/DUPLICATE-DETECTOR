"""FastAPI application entrypoint for DupDetect (Đề tài 06)."""

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.schemas import (
    BloomCheckRequest,
    BloomCheckResponse,
    ClusterRequest,
    ClusterResponse,
    CodeCompareRequest,
    CodeCompareResponse,
    CompareResponse,
    DocumentInput,
    ErrorResponse,
    QuerySimilarRequest,
    QuerySimilarResponse,
    RecordInput,
    UploadResponse,
)
from api.service import DupDetectService

app = FastAPI(
    title="DupDetect API",
    description="REST API for near-duplicate document detection and record linkage (Topic 06).",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

service = DupDetectService()


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """R6: Gracefully handle malformed input without crashing."""
    body = ErrorResponse(
        error_code="INVALID_INPUT",
        message="Input data failed validation.",
        detail=str(exc.errors()),
    )
    return JSONResponse(status_code=422, content=body.model_dump())


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "dupdetect-api"}


@app.post("/api/v1/documents/upload", response_model=UploadResponse)
def upload_documents(docs: list[DocumentInput]) -> UploadResponse:
    if not docs:
        raise HTTPException(status_code=400, detail="Document list cannot be empty.")
    return service.ingest_documents(docs)


@app.post("/api/v1/records/upload", response_model=UploadResponse)
def upload_records(records: list[RecordInput]) -> UploadResponse:
    if not records:
        raise HTTPException(status_code=400, detail="Record list cannot be empty.")
    return service.ingest_records(records)


@app.post("/api/v1/query/similar", response_model=QuerySimilarResponse)
def query_similar(req: QuerySimilarRequest) -> QuerySimilarResponse:
    return service.query_similar(req)


@app.post("/api/v1/cluster", response_model=ClusterResponse)
def cluster_documents(req: ClusterRequest) -> ClusterResponse:
    return service.cluster_documents(threshold=req.threshold, shingle_k=req.shingle_k)


@app.post("/api/v1/bloom/check", response_model=BloomCheckResponse)
def bloom_check(req: BloomCheckRequest) -> BloomCheckResponse:
    return service.bloom_check(req.item)


@app.post("/api/v1/code/compare", response_model=CodeCompareResponse)
def compare_code(req: CodeCompareRequest) -> CodeCompareResponse:
    return service.compare_code(req)


@app.get("/api/v1/compare", response_model=CompareResponse)
def compare_pair(
    doc_a_id: str = Query(..., min_length=1),
    doc_b_id: str = Query(..., min_length=1),
) -> CompareResponse:
    try:
        return service.compare_pair(doc_a_id, doc_b_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
