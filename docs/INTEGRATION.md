# Hướng dẫn tích hợp với thuật toán lõi của nhóm

Bản đóng gói này là baseline frontend/QA độc lập vì chưa có API hoặc mã nguồn lõi thực tế của nhóm. Không nên tuyên bố đây chính là thuật toán cuối cùng của nhóm nếu nhóm đang triển khai một metric hoặc pipeline khác.

## 1. Giao diện dữ liệu chung

Frontend chuẩn hóa bản ghi thành dạng:

```python
{"id": "DOC-001", "title": "Tên tài liệu", "content": "Nội dung văn bản"}
```

Thuật toán nên nhận `list[dict]` theo schema trên và trả về cặp chỉ số bản ghi hoặc cặp ID cùng score. Nếu output lõi có dạng khác, tạo adapter riêng, không sửa parser của frontend một cách tùy tiện.

## 2. Vị trí cần thay/nối

- `dupdetect/io_utils.py`: đọc dữ liệu và ánh xạ các cột đầu vào.
- `dupdetect/core.py::optimized_pairs`: điểm nối thuật toán nhóm. Có thể thay phần tạo candidate/đo similarity hoặc gọi hàm từ module của thành viên phụ trách thuật toán.
- `dupdetect/core.py::brute_force_pairs`: giữ làm lời giải đối chứng đơn giản nếu metric cuối cùng vẫn có thể tính trực tiếp.
- `dupdetect/core.py::DuplicatePair`: adapter đầu ra thống nhất cho UI: `left_index`, `right_index`, `left_id`, `right_id`, `similarity`, `common_tokens`.
- `app.py`: chỉ gọi `detect_duplicates()` và hiển thị kết quả; cố gắng không nhúng thuật toán trực tiếp vào giao diện.

## 3. Quy trình ghép nhánh

1. Chốt định nghĩa “trùng lặp”: exact match, Jaccard, cosine/TF-IDF, MinHash/LSH hay mô hình embedding.
2. Chốt cách chuẩn hóa và metric threshold; cùng định nghĩa phải dùng ở optimized và brute-force.
3. Thêm adapter gọi thuật toán lõi, chuyển output về `DuplicatePair`.
4. Thêm fixture nhỏ có kết quả kỳ vọng thủ công.
5. Kiểm tra output tối ưu so với brute-force trên tập nhỏ và dữ liệu sinh.
6. Chạy `python -m pytest -q`, `python scripts/run_mutation_tests.py`, benchmark.
7. Chỉ ghi kết quả thực nghiệm sau khi chạy trên phiên bản code đã tích hợp.

## 4. Lưu ý về gom nhóm

Hiện tại `build_duplicate_groups()` dùng connected components. Đây là lựa chọn có tính bắc cầu: A-B và B-C sẽ gom A, B, C. Nếu đặc tả nhóm yêu cầu mọi cặp trong cùng nhóm đều phải đạt threshold (complete-linkage/clique), cần thay đổi thuật toán gom nhóm và test tương ứng.
