# Lõi toán học: phát hiện trùng lặp và hợp nhất văn bản

## M1. Tập hợp và ánh xạ
- D: tập tài liệu (chuỗi Unicode).
- ν : D → D: chuẩn hoá (NFC, gập hoa/thường, gộp khoảng trắng), ν∘ν = ν.
- S : D → P_fin(Σᵏ): tập k-shingle (k từ liên tiếp) của ν(d). Văn bản ngắn hơn k từ cho một shingle; văn bản rỗng cho ∅.

## M2. Quan hệ
- Trùng chính xác: d₁ ≡ d₂ ⇔ ν(d₁) = ν(d₂). Đây là quan hệ tương đương.
- Gần trùng: d₁ ~θ d₂ ⇔ d_J(S d₁, S d₂) ≤ θ. Phản xạ, đối xứng, **không bắc cầu**.
  Phản ví dụ (θ = 1/3): {1,2}, {1,2,3}, {2,3}.
- Cụm: D / ≈θ, với ≈θ là bao đóng tương đương của ~θ (thành phần liên thông).
  Hệ quả: hai tài liệu cùng cụm có thể cách nhau hơn θ (hiệu ứng dây chuyền).

## M3. Metric và xấp xỉ
- d_J(A,B) = |A △ B| / |A ∪ B|, quy ước d_J(∅,∅) = 0.
- d_J là metric trên P_fin(Σᵏ), là giả metric trên D (vì S d₁ = S d₂ không kéo theo d₁ = d₂).
- Bất đẳng thức tam giác: đặt T = |A∪B∪C|, s = |B \ (A∪C)|. Khi A∪C ≠ ∅:
  d(A,C) ≤ (|A△C| + s)/T ≤ (|A△B| + |B△C|)/T ≤ d(A,B) + d(B,C).
- MinHash (A, B ≠ ∅, hoán vị min-wise độc lập): P[min π(A) = min π(B)] = J = 1 − d_J.
  Với m hàm độc lập: P(|Ĵ − J| ≥ ε) ≤ 2·exp(−2mε²).
- LSH với b dải, mỗi dải r hàng (m = b·r): P[thành ứng viên] = 1 − (1 − Jʳ)ᵇ.

## M4. Hợp nhất
- Mỗi tài liệu là ánh xạ U(d): khoá ν(đoạn) → (vị trí, đoạn gốc).
- A ⊔ B: hợp các khoá; khoá trùng lấy cặp nhỏ nhất theo thứ tự từ điển.
- ⊔ giao hoán, kết hợp, luỹ đẳng (nửa dàn), nên kết quả không phụ thuộc thứ tự gộp.
- Xuất văn bản: sắp theo (vị trí, khoá). Thứ tự đọc chỉ được giữ gần đúng.
- Giới hạn: chỉ khử đoạn trùng sau chuẩn hoá; đoạn được diễn đạt lại vẫn giữ cả hai.

## M5. Độ phức tạp
n tài liệu, mỗi tài liệu L từ, s ≤ L shingle, m hàm băm, b dải, C cặp ứng viên, U đoạn trong một cụm.

| Bước | Thời gian |
|---|---|
| Shingling | O(nLk) |
| MinHash | O(nms), bộ nhớ chữ ký O(nm) |
| LSH chia xô | O(nm) kỳ vọng |
| Kiểm tra ứng viên | O(Cs) kỳ vọng, C = Θ(n²) khi xấu nhất |
| Union-Find | O((n + C) α(n)) |
| Hợp nhất một cụm | O(U log U) phép so sánh khoá |

Bản Python ở đây là bản tham chiếu, so mọi cặp: O(n²s). MinHash/LSH chưa được cài đặt.

## M6. Phạm vi kiểm chứng
| Tính chất | Lean 4 | Kiểm thử Python |
|---|---|---|
| d_J là metric | ✓ | ✓ |
| Gần trùng không bắc cầu | ✓ | |
| Bao đóng là quan hệ tương đương nhỏ nhất | ✓ | ✓ (phân hoạch, bất biến thứ tự) |
| Hợp nhất là nửa dàn | ✓ (mức tập khoá) | ✓ (cả đại diện) |
| Chuẩn hoá luỹ đẳng | | ✓ |
| MinHash, LSH, độ phức tạp | | chứng minh/trích dẫn trên giấy |

Lean kiểm chứng **mô hình**, không kiểm chứng mã Python. Cầu nối giữa hai bên là kiểm thử.
