"""API integration tests covering F1-F6 and malformed-input handling (R6)."""

from fastapi.testclient import TestClient

from api.main import app, service

client = TestClient(app)


def setup_function() -> None:
    service.clear()


def test_health_and_validation_error_r6() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

    bad_resp = client.post("/api/v1/query/similar", json={"text": "", "threshold": 1.5})
    assert bad_resp.status_code == 422
    assert bad_resp.json()["error_code"] == "INVALID_INPUT"


def test_full_workflow_f1_to_f6() -> None:
    # F1: Upload documents
    up = client.post(
        "/api/v1/documents/upload",
        json=[
            {"doc_id": "d1", "content": "Đại học Việt Nhật Hà Nội"},
            {"doc_id": "d2", "content": "Đại học Việt Nhật tại Hà Nội"},
            {"doc_id": "d3", "content": "Bài toán tối ưu tổ hợp"},
        ],
    )
    assert up.status_code == 200
    assert up.json()["total_documents"] == 3

    # F2: Query similar (MinHash & SimHash)
    q = client.post(
        "/api/v1/query/similar",
        json={"text": "Đại học Việt Nhật Hà Nội", "threshold": 0.5, "method": "minhash"},
    )
    assert q.status_code == 200
    assert len(q.json()["matches"]) >= 1
    assert "MinHash" in q.json()["matches"][0]["explanation"]

    q_sh = client.post(
        "/api/v1/query/similar",
        json={"text": "Đại học Việt Nhật Hà Nội", "threshold": 0.5, "method": "simhash"},
    )
    assert q_sh.status_code == 200
    assert len(q_sh.json()["matches"]) >= 1
    assert "SimHash" in q_sh.json()["matches"][0]["explanation"]

    # F3: Cluster
    cl = client.post("/api/v1/cluster", json={"threshold": 0.5, "shingle_k": 3})
    assert cl.status_code == 200
    assert cl.json()["total_clusters"] == 2
    for cinfo in cl.json()["clusters"]:
        if len(cinfo["doc_ids"]) > 1:
            assert cinfo["min_pair"] is not None

    # F3 edge case: identical documents in a cluster still report min_pair
    service.clear()
    client.post(
        "/api/v1/documents/upload",
        json=[
            {"doc_id": "dup1", "content": "Nội dung giống hệt nhau hoàn toàn"},
            {"doc_id": "dup2", "content": "Nội dung giống hệt nhau hoàn toàn"},
        ],
    )
    cl_ident = client.post("/api/v1/cluster", json={"threshold": 0.5, "shingle_k": 3})
    assert cl_ident.status_code == 200
    assert cl_ident.json()["clusters"][0]["min_pair"] == ["dup1", "dup2"]
    assert cl_ident.json()["clusters"][0]["min_pair_similarity"] == 1.0

    # F4: Bloom check (real bit-array filter)
    service.clear()
    client.post(
        "/api/v1/documents/upload",
        json=[
            {"doc_id": "d1", "content": "Đại học Việt Nhật Hà Nội"},
            {"doc_id": "d2", "content": "Đại học Việt Nhật tại Hà Nội"},
        ],
    )
    bl = client.post("/api/v1/bloom/check", json={"item": "Đại học Việt Nhật Hà Nội"})
    assert bl.status_code == 200
    assert bl.json()["probably_present"] is True
    assert "Bloom filter" in bl.json()["explanation"]

    bl_miss = client.post("/api/v1/bloom/check", json={"item": "Không hề tồn tại 99999"})
    assert bl_miss.status_code == 200
    assert bl_miss.json()["probably_present"] is False

    # F5: Code compare (real Winnowing)
    cc = client.post(
        "/api/v1/code/compare",
        json={
            "language": "python",
            "source_a": "def f(x): return x + 1",
            "source_b": "def g(y): return y + 1",
        },
    )
    assert cc.status_code == 200
    assert cc.json()["similarity"] == 1.0
    assert "Winnowing" in cc.json()["explanation"]

    # F6: Side-by-side compare
    cmp = client.get("/api/v1/compare", params={"doc_a_id": "d1", "doc_b_id": "d2"})
    assert cmp.status_code == 200
    assert cmp.json()["jaccard_score"] > 0.0
