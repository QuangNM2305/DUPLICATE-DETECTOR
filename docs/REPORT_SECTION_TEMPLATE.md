# Mẫu nội dung báo cáo cho phần Frontend & QA

## 1. Giới thiệu phần đảm nhiệm

Phần Frontend & QA xây dựng giao diện để người dùng tải dữ liệu, cấu hình ngưỡng phát hiện, xem các cặp tài liệu tương đồng, kiểm tra giải thích và theo dõi nhóm bản ghi trùng. Song song, phần thực nghiệm đánh giá thời gian/bộ nhớ so với brute-force; phần QA kiểm tra tính đúng đắn qua unit tests và mutation tests.

## 2. Thiết kế giao diện

Mô tả các màn hình:

- Tải CSV/JSON/JSONL và ánh xạ cột ID/title/content.
- Bảng cặp trùng và giải thích dựa trên token chung, Jaccard score.
- Nhóm bản ghi theo thành phần liên thông; xuất CSV.
- Trang thực nghiệm và QA.

Chèn ảnh chụp màn hình từ ứng dụng chạy thực tế tại đây.

## 3. Thiết kế kiểm thử

- Unit tests: chuẩn hóa văn bản, Jaccard, điều kiện threshold, so sánh tối ưu với brute-force, Union-Find, parser dữ liệu.
- Mutation tests: case-sensitive normalization, điều kiện `>` thay cho `>=`, thiếu candidate trong inverted index, không hợp nhất nhóm bắc cầu.
- Kết quả đã kiểm tra trong môi trường tạo bộ mã: 12 unit tests passed; 4/4 mutant killed. Chạy lại trước khi nộp để xác nhận phiên bản tích hợp.

## 4. Thiết kế thực nghiệm

Mô tả seed, kích thước dữ liệu, tỷ lệ bản sao, threshold, số lần lặp, công cụ đo thời gian/bộ nhớ. Chèn bảng CSV và ba biểu đồ được tạo từ `python scripts/run_experiments.py`.

## 5. Nhận xét

Không kết luận chỉ từ speedup. Phân tích ảnh hưởng phân bố token, số candidate, bộ nhớ của inverted index, kích thước dữ liệu, phần cứng và hạn chế của dữ liệu tổng hợp. Nêu rõ thuật toán/metric cuối cùng của nhóm có giống baseline trong bộ giao diện hay đã thay đổi.

## 6. Hạn chế và hướng cải tiến

Các hướng có thể xem xét: kiểm thử thêm dữ liệu PDF/OCR; chuẩn hóa tiếng Việt có dấu/không dấu theo đặc tả; so sánh TF-IDF/cosine hoặc MinHash nếu dự án cần; đo RSS; bổ sung kiểm thử property-based và kiểm thử giao diện tự động.
