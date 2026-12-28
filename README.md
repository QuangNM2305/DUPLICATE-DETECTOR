<div align="center">

# 🔎 DupDetect — Duplicate Detection & Record Linkage

**Đề tài 06 · Học phần Toán rời rạc (Discrete Mathematics) · Trường Đại học Việt Nhật – ĐHQGHN**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.6-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.44.1-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Lean 4](https://img.shields.io/badge/Lean%204-v4.24.0%20%2B%20Mathlib-blue)](https://lean-lang.org/)
[![Tests](https://img.shields.io/badge/Tests-146%20passed-2ea44f?logo=pytest&logoColor=white)](#-kiểm-thử--kiểm-tra-chất-lượng)
[![Coverage](https://img.shields.io/badge/Branch%20Coverage-%3E95%25-brightgreen)](#-kiểm-thử--kiểm-tra-chất-lượng)
[![Mypy](https://img.shields.io/badge/Mypy-strict%200%20errors-blue)](#-kiểm-thử--kiểm-tra-chất-lượng)
[![Release](https://img.shields.io/badge/Release-v1.0-indigo)](https://github.com/QuangNM2305/DUPLICATE-DETECTOR/releases/tag/v1.0)

[Tính năng F1–F6](#-tính-năng-chính-f1f6) • [Kiến trúc](#-kiến-trúc-hệ-thống) • [Khởi chạy nhanh](#-khởi-chạy-nhanh) • [Thực nghiệm N1–N4](#-kết-quả-thực-nghiệm-tiêu-chuẩn-n1n4) • [Lean 4](#-kiểm-chứng-hình-thức-bằng-lean-4)

</div>

> **DupDetect** là hệ thống phát hiện tài liệu trùng lặp, liên kết bản ghi (Record Linkage) và kiểm tra đạo văn mã nguồn quy mô lớn, xây dựng hoàn toàn bằng **Pure Python** cho phần lõi thuật toán (MinHash, LSH, SimHash, PPJoin, Bloom Filter, Winnowing, DSU), kết hợp **FastAPI** + **Streamlit** và được kiểm chứng hình thức các tính chất toán học bằng **Lean 4 (Mathlib)**.

---

## ✨ Tính năng chính (F1–F6)

| Mã | Chức năng | Thuật toán / Công nghệ |
|---|---|---|
| **F1** | Tải lên kho tài liệu (`CSV`, `JSON`, `JSONL`, `TXT`) hoặc bảng bản ghi; chuẩn hóa tiếng Việt Unicode NFC/NFD | `core/text_utils.py`, `dupdetect/io_utils.py` |
| **F2** | Truy vấn tài liệu tương tự theo ngưỡng $\tau$ | **MinHash** (Jaccard) & **SimHash** (Cosine / Hamming) |
| **F3** | Gom cụm toàn bộ kho, hiển thị cặp tương tự thấp nhất & đề xuất bản ghi đại diện | **LSH Banding** + **Disjoint Set Union (DSU)** |
| **F4** | Kiểm tra nhanh phần tử đã tồn tại trong kho | **Bloom Filter** (`bytearray` + double hashing `BLAKE2b`) |
| **F5** | Phát hiện trùng lặp mã nguồn (`Python`, `C`, `C++`) bỏ chú thích & chuẩn hóa định danh | **Code Tokenizer** + **Winnowing** |
| **F6** | Giao diện hiển thị 2 tài liệu / 2 bài nộp cạnh nhau, tô sáng phần trùng khớp | **Streamlit** + **FastAPI REST API** |

---

## 🏗 Kiến trúc hệ thống

```mermaid
flowchart LR
    UI["Streamlit Web UI (app.py)"] -->|HTTP REST /api/v1/*| API["FastAPI Backend (api/)"]
    API --> Core["Pure Python Core (core/, src/, dedup/)"]
    Core --> Algos["MinHash · LSH · PPJoin · SimHash · Bloom · Winnowing · DSU"]
    Formal["Lean 4 + Mathlib (lean/)"] -.->|Formal Verification| Core
```

<details>
<summary>📁 <b>Xem chi tiết cấu trúc thư mục</b></summary>

- `app.py`, `run_app.bat`, `run_app.sh`: Giao diện web tương tác Streamlit (F1–F6, Dashboard KPI, Cluster Network, LSH S-Curve, Benchmark, QA).
- `dupdetect/`: Module hỗ trợ Frontend/QA (parser CSV/JSON, sinh dữ liệu tổng hợp, benchmark, mutation testing).
- `core/`: Tiện ích chuẩn hóa văn bản tiếng Việt, shingling, Jaccard, Union-Find, `BloomFilter`, `SimHash`, `Winnowing` và `PPJoin`.
- `dedup/`: Bản cài đặt tham chiếu mô hình toán học M1–M4 (`core.py`).
- `src/`:
  - `src/algorithms/`: Thư viện thuật toán thuần Python 3.11+ (`shingling`, `minhash`, `lsh`, `levenshtein`, `jaro_winkler`, `blocking`, `dsu`, `similarity`, `pipeline`).
  - `src/optimization/`: Profiler (`time.perf_counter`, `cProfile`, `tracemalloc`) và tối ưu hóa (`array('Q')`, `bytes` LSH keys, memoization, Mersenne folding).
- `api/`: Lớp dịch vụ REST API FastAPI (`main.py`, `schemas.py`, `service.py`).
- `tests/`: 146 bài kiểm thử (unit, property-based Hypothesis, API integration, QA & benchmarks).
- `experiments/`: Script chạy demo, tạo biểu đồ SVG và kiểm chứng quy mô lớn N1–N4 (`results/`, `plots/`).
- `docs/`: Báo cáo PDF (`Bao_cao_DupDetect.pdf`), đặc tả mô hình (`MODEL.md`), tài liệu thiết kế & phân tích độ phức tạp.
- `lean/`: Chứng minh hình thức bằng Lean 4 (`v4.24.0` + Mathlib: `DedupCore.lean`, `DedupCore/Basic.lean`).

</details>

---

## 🚀 Khởi chạy nhanh

### 1. Cài đặt & Chạy cục bộ (Local)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Khởi chạy Backend FastAPI (Swagger UI: http://127.0.0.1:8000/docs)
uvicorn api.main:app --reload --port 8000

# Khởi chạy Giao diện Streamlit (http://localhost:8501)
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### 2. Chạy bằng Docker

```bash
docker compose up --build
```
- API & Swagger UI: `http://localhost:8000/docs` · Healthcheck: `http://localhost:8000/health`

---

## 📊 Kết quả thực nghiệm tiêu chuẩn (N1–N4)

| Tiêu chí | Quy mô & Đối chứng | Kết quả đo thực tế |
|---|---|---|
| **N1** | **1,000,000** tài liệu tổng hợp & **10,000** bài Wikipedia tiếng Việt (`CC BY-SA 4.0`) | Gom cụm $10^6$ tài liệu trong **299.54s** (< 1 giờ); Wikipedia tiếng Việt **Recall = 1.0000** |
| **N2** | **100,000** tài liệu (LSH vs. `datasketch` 2.1.0 & PPJoin) | Giảm **3.78 bậc độ lớn** cặp ứng viên; Recall chênh **0.0000**; nhanh hơn **3.77×** `datasketch` |
| **N3** | **1,000,000** phần tử (Bloom Filter) | Tỉ lệ FP thực nghiệm **0.00977** vs lý thuyết **0.01004** (sai số **2.68%** < 10%) |
| **N4** | Mã nguồn Python có nhãn (Winnowing vs. `JPlag v5.1.0`) | Winnowing đạt **Precision = 1.0, Recall = 1.0, F1 = 1.0** |

### 📈 Biểu đồ trực quan

<div align="center">
  <img src="experiments/plots/pipeline_candidates_comparison.svg" alt="Pipeline Candidates Comparison" width="48%" />
  <img src="experiments/plots/minhash_memory_comparison.svg" alt="MinHash Memory Comparison" width="48%" />
</div>

<div align="center">
  <img src="outputs/benchmark_speedup.png" alt="Benchmark Speedup" width="75%" />
</div>

---

## 🧪 Kiểm thử & Kiểm tra chất lượng

```powershell
pytest --cov=core --cov=src --cov=api --cov-branch --cov-report=term-missing --cov-fail-under=85
mypy core src api
flake8 core src api tests
```

## 📐 Kiểm chứng hình thức bằng Lean 4

```powershell
cd lean
lake exe cache get
lake build
```
