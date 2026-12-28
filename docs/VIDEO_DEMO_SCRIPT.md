# Kịch bản video demo DupDetect (khoảng 3 phút 30 giây)

## 0:00–0:25 — Giới thiệu

“DupDetect là công cụ phát hiện tài liệu trùng lặp và hợp nhất bản ghi. Phần demo tập trung vào giao diện, giải thích kết quả, thực nghiệm hiệu năng và kiểm thử.”

## 0:25–1:15 — Tải dữ liệu và phân tích

- Mở ứng dụng Streamlit.
- Dùng file `sample_data/demo_documents.csv` hoặc tải một file CSV khác.
- Chỉ ra bước ánh xạ cột ID, tiêu đề, nội dung.
- Chọn ngưỡng Jaccard 0.75, chọn Inverted Index và nhấn phân tích.

Lời dẫn: “Ứng dụng hiển thị số bản ghi, số cặp trùng và số nhóm. Mỗi cặp có điểm tương đồng và token chung để giải thích vì sao hệ thống đánh dấu trùng.”

## 1:15–1:55 — Nhóm bản ghi và đối chứng

- Chọn một cặp để xem hai nội dung đặt cạnh nhau.
- Chỉ ra nhóm liên thông và nút tải CSV.
- Chuyển sang Brute-force, chạy lại và so sánh kết quả.

Lời dẫn: “Brute-force là baseline kiểm chứng, còn Inverted Index giảm số cặp cần xác minh. Với cùng dữ liệu và cùng ngưỡng, hai phương pháp phải cho cùng tập cặp.”

## 1:55–2:50 — Thực nghiệm

- Mở tab Thực nghiệm R5/R8.
- Giữ seed 42, tỷ lệ bản sao 20%, chọn N=100, 250, 500.
- Chạy benchmark; chỉ vào bảng thời gian, bộ nhớ và biểu đồ speedup.

Lời dẫn: “Dữ liệu được sinh lại từ seed cố định. Chương trình kiểm tra tính tương đương đầu ra trước khi ghi nhận số đo. Thời gian và bộ nhớ thực tế có thể thay đổi theo máy.”

## 2:50–3:20 — Kiểm thử QA

- Mở tab Kiểm thử QA, chạy mutation tests.
- Mở terminal và chạy `python -m pytest -q`.

Lời dẫn: “Các mutant mô phỏng lỗi chuẩn hóa, điều kiện ngưỡng, sinh candidate và gom nhóm. Unit tests kiểm tra các chức năng lõi và đối chiếu với brute-force.”

## 3:20–3:30 — Kết luận

“Phần Frontend & QA cung cấp luồng sử dụng, khả năng giải thích, thực nghiệm có thể tái lập và các kiểm thử đối chứng cho DupDetect.”

**Lưu ý quay:** đóng thông báo cá nhân, phóng to terminal/chữ, không đưa dữ liệu cá nhân hoặc tài liệu nhạy cảm lên video.
