# DupDetect — Hệ thống Phát hiện Tài liệu Trùng lặp & Hợp nhất Bản ghi (Đề tài 06)

Phần mã nguồn lõi toán học,thuật toán lõi,dịch vụ REST API Backend và giao diện Frontend/QA Streamlit cho học phần Toán rời rạc.

## Cấu trúc thư mục

- `app.py`, `run_app.bat`, `run_app.sh`: Giao diện web tương tác Streamlit của Member 4 (upload dữ liệu CSV/JSON/JSONL, phát hiện trùng lặp, gom nhóm, benchmark, mutation testing).
- `dupdetect/`: Module hỗ trợ Frontend/QA (parser CSV/JSON, sinh dữ liệu tổng hợp, benchmark, mutation testing và baseline Inverted Index).
- `sample_data/`: Dữ liệu mẫu (`demo_documents.csv`).
- `scripts/`: Script chạy thực nghiệm (`run_experiments.py`) và kiểm thử đột biến (`run_mutation_tests.py`).
- `outputs/`: Kết quả benchmark CSV và biểu đồ PNG (`benchmark_time.png`, `benchmark_memory.png`, `benchmark_speedup.png`).
- `dedup/`: Bản cài đặt tham chiếu mô hình toán học M1–M4 của Member 1 (`core.py`: `normalize`, `shingles`, `jdist`, `clusters`, `units`, `merge`, `render`).
- `core/`: Tiện ích chuẩn hóa văn bản tiếng Việt, shingling cơ bản, Jaccard, Union-Find, `BloomFilter`, `SimHash`, `Winnowing` và `PPJoin`.
- `src/`:
  - `src/algorithms/`: Thư viện thuật toán thuần Python 3.11+ (`shingling`, `minhash`, `lsh`, `levenshtein`, `jaro_winkler`, `blocking`, `dsu`, `similarity`, `pipeline`).
  - `src/optimization/`: Profiler (`time.perf_counter`, `cProfile`, `tracemalloc`) và tối ưu hóa (`array('Q')`, `bytes` LSH keys, memoization, Mersenne folding).
- `api/`: Lớp dịch vụ REST API FastAPI (`main.py`, `schemas.py`, `service.py`).
- `tests/`: Unit tests, property-based tests (Hypothesis), API integration tests, QA tests và benchmarks (`tests/unit/`, `tests/benchmark/`, `test_api.py`, `test_core.py`, `test_invariants.py`, `test_frontend_qa_core.py`, `test_io_utils.py`, `test_mutation_testing.py`).
- `experiments/`: Script chạy demo (`scripts/run_demo.py`), tạo biểu đồ (`scripts/generate_plots.py`), kiểm chứng Bloom N3 $10^6$ (`scripts/verify_bloom_n3.py`), dữ liệu kết quả (`results/`) và biểu đồ SVG (`plots/`).
- `docs/`: Đặc tả mô hình toán học (`MODEL.md`), tài liệu thiết kế thuật toán, phân tích độ phức tạp, báo cáo tối ưu, hướng dẫn người dùng (`USER_GUIDE.md`), thực nghiệm (`EXPERIMENTS.md`), tích hợp (`INTEGRATION.md`, `integration_notes.md`) và kịch bản demo (`VIDEO_DEMO_SCRIPT.md`).
- `lean/`: Chứng minh hình thức bằng Lean 4 (`v4.24.0` + Mathlib: `DedupCore.lean`, `DedupCore/Basic.lean`, `lakefile.toml`, `lean-toolchain`, `DupDetectProof.lean`).

## Khởi chạy nhanh bằng Docker

```bash
docker compose up --build
```

Sau khi chạy:
- API & Swagger UI: `http://localhost:8000/docs`
- Healthcheck: `http://localhost:8000/health`

## Cài đặt & Chạy cục bộ (Local)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

uvicorn api.main:app --reload --port 8000
```

Chạy giao diện web Streamlit (Member 4):

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Chạy demo & thực nghiệm:

```powershell
$env:PYTHONPATH = "."
python experiments/scripts/run_demo.py
python scripts/run_experiments.py
python scripts/run_mutation_tests.py
```

## Kiểm thử & Kiểm tra chất lượng

```powershell
pytest --cov=core --cov=src --cov=api --cov-branch --cov-report=term-missing --cov-fail-under=85
mypy core src api
flake8 core src api tests
```

## Kiểm chứng hình thức bằng Lean 4

```powershell
cd lean
lake exe cache get
lake build
```
