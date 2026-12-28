# Hướng dẫn sử dụng DupDetect

## A. Khởi động

1. Cài Python 3.10+.
2. Mở terminal tại thư mục dự án.
3. Tạo môi trường ảo và cài thư viện:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

4. Chạy `python -m streamlit run app.py`.
5. Mở URL local Streamlit in ra terminal.

## B. Phân tích tài liệu

- Tệp được hỗ trợ: CSV, JSON array/object, JSON Lines/NDJSON.
- Nội dung bắt buộc là một trường dạng văn bản. Hãy chọn đúng cột tại **Cột nội dung**.
- ID và tiêu đề là tùy chọn; nếu không có ID, chương trình tự tạo `R0001`, `R0002`, ...
- Nếu ID nguồn bị lặp, chương trình thêm hậu tố `#2`, `#3`, ... để có khóa hiển thị duy nhất.
- Ngưỡng Jaccard thuộc (0, 1]. `1.0` chỉ nhận nội dung có cùng tập token; ngưỡng thấp hơn chấp nhận khác biệt lớn hơn.
- Chọn phương pháp tối ưu để chạy Inverted Index, hoặc brute-force để đối chiếu.

## C. Đọc kết quả

- **Cặp trùng:** từng cặp bản ghi thỏa ngưỡng; độ tương đồng và token chung dùng để giải thích.
- **Nhóm trùng:** mỗi nhóm là thành phần liên thông của đồ thị cặp trùng. Nếu A trùng B và B trùng C, cả ba nằm cùng một nhóm ngay cả khi A-C không trực tiếp đạt ngưỡng.
- **CSV nhóm trùng:** chỉ chứa bản ghi thuộc ít nhất một nhóm trùng.
- Không có cặp trùng không đồng nghĩa tài liệu hoàn toàn khác về ngữ nghĩa; baseline hiện tại chỉ đo tương đồng token.

## D. Thực nghiệm

1. Chọn kích thước N, seed, tỷ lệ bản sao và ngưỡng.
2. Nhấn **Chạy benchmark**.
3. Bảng kết quả bao gồm số cặp trùng, thời gian của hai cách, hệ số tăng tốc và bộ nhớ cấp phát đỉnh.
4. Kiểm tra cột `duplicate_pairs` và unit test trước khi diễn giải hiệu năng. Nếu hai cách không trả về cùng cặp, benchmark sẽ dừng và báo lỗi.
5. Tải CSV để đưa vào báo cáo.

## E. QA

Trong tab **Kiểm thử QA**, nhấn **Chạy mutation tests**. Bốn mutant đại diện phải có trạng thái KILLED. Trong terminal chạy thêm:

```bash
python -m pytest -q
```

Kết quả đã kiểm thử khi đóng gói: 12 unit tests passed; mutation checks: 4/4 killed. Hãy chạy lại trên máy nộp bài để xác minh môi trường thực tế.
