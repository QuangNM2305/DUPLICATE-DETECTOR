# Thiết kế thực nghiệm R5/R8 — DupDetect

## 1. Mục tiêu

So sánh cách tìm cặp trùng tối ưu bằng Inverted Index với lời giải đối chứng brute-force về:

- Thời gian thực thi.
- Bộ nhớ cấp phát đỉnh của Python.
- Tính đúng đắn: hai phương pháp phải tạo cùng tập cặp trùng.

## 2. Dữ liệu

Dữ liệu được sinh trong `dupdetect/synthetic.py` bằng `random.Random(seed)`, không phụ thuộc trạng thái random toàn cục. Mỗi tài liệu gốc có một tập token riêng; bản sao được tạo bằng cách thay một hoặc hai token của tài liệu nguồn. Do đó, quan hệ trùng đã biết trước và có thể tái lập với cùng seed, kích thước và tỷ lệ bản sao.

Tham số mặc định của script:

| Tham số | Giá trị |
|---|---:|
| Seed | 42 |
| Kích thước | 100, 250, 500 |
| Tỷ lệ bản sao sinh thêm | 20% |
| Token mỗi tài liệu | 18 |
| Ngưỡng Jaccard | 0.75 |
| Số lần đo thời gian | 2 |

## 3. Biến và cách đo

- Biến độc lập: số bản ghi N, phương pháp xử lý.
- Biến kiểm soát: seed, tỷ lệ bản sao, số token/tài liệu, ngưỡng tương đồng, phiên bản Python và phần cứng trong cùng một lần chạy.
- Biến phụ thuộc: thời gian trung bình (ms), bộ nhớ cấp phát đỉnh (KiB), số cặp trùng.
- Thời gian dùng `time.perf_counter()`; kết quả là trung bình của số lần lặp cấu hình.
- Bộ nhớ dùng `tracemalloc.get_traced_memory()`. Đây là bộ nhớ cấp phát Python quan sát được, không phải RSS tổng của tiến trình.
- Trước khi ghi nhận số đo, benchmark so sánh tập `(left_id, right_id)` của hai thuật toán và báo lỗi nếu khác nhau.

## 4. Số liệu kiểm tra trong môi trường tạo bộ mã

Lần chạy xác minh trong môi trường tạo bộ mã đã ghi `outputs/benchmark_results.csv`:

| Số bản ghi | Cặp trùng | Inverted Index (ms) | Brute-force (ms) | Speedup |
|---:|---:|---:|---:|---:|
| 100 | 20 | 6.775 | 11.168 | 1.648× |
| 250 | 50 | 10.640 | 81.757 | 7.684× |
| 500 | 100 | 36.618 | 324.606 | 8.865× |

Đây chỉ là kết quả của một môi trường chạy cụ thể, không phải con số đảm bảo trên máy khác. Các biểu đồ `benchmark_time.png`, `benchmark_memory.png`, `benchmark_speedup.png` cũng được tạo trong `outputs/`. Chạy `python scripts/run_experiments.py` để tạo số liệu và biểu đồ mới trước khi đưa vào báo cáo cuối cùng.

## 5. Hạn chế và diễn giải

- Inverted Index hiệu quả khi token được phân bố tương đối chọn lọc. Nếu một token rất phổ biến xuất hiện ở hầu hết tài liệu, lượng candidate tăng và lợi thế có thể giảm.
- Cả hai phương pháp dùng cùng metric Jaccard, nên kiểm chứng tính tương đương không chứng minh Jaccard là metric tốt nhất cho mọi loại tài liệu.
- Bộ dữ liệu sinh có cấu trúc kiểm soát, chưa đại diện đầy đủ cho PDF/OCR, văn bản đa ngôn ngữ, lỗi chính tả, từ đồng nghĩa hay tài liệu có bố cục phức tạp.
- Kết quả bộ nhớ phụ thuộc cách Python quản lý đối tượng và `tracemalloc`; muốn đánh giá RSS hệ thống nên bổ sung phép đo tiến trình riêng.

## 6. Đầu ra

- Ứng dụng: bảng, biểu đồ thời gian, biểu đồ bộ nhớ, biểu đồ speedup.
- CSV: `outputs/benchmark_results.csv`.
- Lệnh chạy: `python scripts/run_experiments.py`.
