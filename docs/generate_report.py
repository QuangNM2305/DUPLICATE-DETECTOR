"""Generate a 25-40 page A4 PDF report for DupDetect (Topic 06) following Appendix A."""

from __future__ import annotations

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
PLOTS_DIR = ROOT / "experiments" / "plots"


def _read_svg(name: str) -> str:
    path = PLOTS_DIR / name
    if path.exists():
        return path.read_text(encoding="utf-8")
    return f"<p><em>[Thiếu biểu đồ: {name}]</em></p>"


HTML_CSS = """
@page {
  size: A4;
  margin: 22mm 20mm 22mm 25mm;
  @bottom-center {
    content: "Trang " counter(page);
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 9.5pt;
    color: #475569;
  }
}
@page :first {
  @bottom-center { content: none; }
}
* { box-sizing: border-box; }
body {
  font-family: "Times New Roman", "Segoe UI", serif;
  font-size: 12pt;
  line-height: 1.55;
  color: #0f172a;
  margin: 0;
  padding: 0;
}
.cover {
  page-break-after: always;
  text-align: center;
  padding-top: 24mm;
  min-height: 245mm;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.cover .uni { font-size: 13pt; font-weight: bold; text-transform: uppercase; letter-spacing: 0.5px; }
.cover .faculty { font-size: 12pt; margin-top: 4px; }
.cover .title-box {
  margin: 24mm auto;
  padding: 12mm 10mm;
  border-top: 2.5px solid #1e3a8a;
  border-bottom: 2.5px solid #1e3a8a;
}
.cover .course { font-size: 13pt; font-weight: bold; color: #1e3a8a; margin-bottom: 10px; }
.cover h1 { font-size: 19pt; line-height: 1.35; margin: 10px 0; color: #0f172a; }
.cover .subtitle { font-size: 12.5pt; font-style: italic; color: #334155; }
.cover .meta { text-align: left; width: 82%; margin: 0 auto; font-size: 11.5pt; line-height: 1.75; }
.cover .footer { font-size: 11.5pt; font-weight: bold; margin-top: 16mm; }

.page-break { page-break-before: always; }
h1, h2, h3, h4 {
  font-family: "Segoe UI", Arial, sans-serif;
  color: #1e3a8a;
  page-break-after: avoid;
}
h1.chapter {
  font-size: 15.5pt;
  border-bottom: 1.5px solid #1e3a8a;
  padding-bottom: 6px;
  margin-top: 0;
  margin-bottom: 14px;
}
h2 { font-size: 13pt; margin-top: 15px; margin-bottom: 8px; }
h3 { font-size: 11.8pt; margin-top: 11px; margin-bottom: 5px; color: #1e293b; }
p { text-align: justify; margin: 0 0 9px 0; }
ul, ol { margin: 0 0 10px 0; padding-left: 22px; }
li { margin-bottom: 4px; text-align: justify; }

.math-box {
  background: #f8fafc;
  border-left: 3px solid #2563eb;
  padding: 9px 13px;
  margin: 10px 0;
  font-family: "Cambria Math", "Times New Roman", serif;
  font-size: 11.5pt;
}
.theorem {
  background: #f0f9ff;
  border: 1px solid #bae6fd;
  border-radius: 4px;
  padding: 9px 13px;
  margin: 10px 0;
}
.theorem strong { color: #0369a1; }
.proof {
  background: #fafafa;
  border-left: 2.5px solid #64748b;
  padding: 8px 12px;
  margin: 8px 0 12px 0;
  font-size: 11.5pt;
}

table {
  width: 100%;
  border-collapse: collapse;
  margin: 11px 0;
  font-size: 10.2pt;
  page-break-inside: avoid;
}
th, td {
  border: 1px solid #cbd5e1;
  padding: 5.5px 7.5px;
  text-align: left;
  vertical-align: top;
}
th {
  background: #e2e8f0;
  font-family: "Segoe UI", Arial, sans-serif;
  font-weight: 600;
  color: #0f172a;
}
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }

pre {
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  border-radius: 4px;
  padding: 8px 10px;
  font-family: "Consolas", "Courier New", monospace;
  font-size: 8.8pt;
  line-height: 1.38;
  white-space: pre-wrap;
  word-break: break-word;
  page-break-inside: avoid;
  margin: 8px 0 11px 0;
}
code {
  font-family: "Consolas", "Courier New", monospace;
  font-size: 9.8pt;
  background: #f1f5f9;
  padding: 1px 4px;
  border-radius: 3px;
}
.figure {
  text-align: center;
  margin: 12px 0;
  page-break-inside: avoid;
}
.figure svg {
  max-width: 94%;
  height: auto;
  border: 1px solid #e2e8f0;
  padding: 6px;
  background: #ffffff;
}
.caption {
  font-size: 10.2pt;
  font-style: italic;
  color: #475569;
  margin-top: 5px;
}
.toc-row {
  display: flex;
  justify-content: space-between;
  border-bottom: 1px dotted #cbd5e1;
  padding: 2.5px 0;
  font-size: 11pt;
}
.toc-row.major { font-weight: bold; margin-top: 5px; color: #1e3a8a; }
"""


def build_html() -> str:
    svg_mem = _read_svg("minhash_memory_comparison.svg")
    svg_cand = _read_svg("pipeline_candidates_comparison.svg")

    template = """<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<title>Báo cáo Đề tài 06 - DupDetect</title>
<style>__CSS__</style>
</head>
<body>

<!-- TRANG BÌA -->
<div class="cover">
  <div>
    <div class="uni">ĐẠI HỌC QUỐC GIA HÀ NỘI</div>
    <div class="uni">TRƯỜNG ĐẠI HỌC VIỆT NHẬT</div>
    <div class="faculty">Khoa Khoa học và Kỹ thuật máy tính</div>
  </div>

  <div class="title-box">
    <div class="course">BÁO CÁO BÀI TẬP LỚN HỌC PHẦN TOÁN RỜI RẠC</div>
    <h1>ĐỀ TÀI 06: DUPDETECT<br/>PHÁT HIỆN TÀI LIỆU TRÙNG LẶP &amp; HỢP NHẤT BẢN GHI</h1>
    <div class="subtitle">Ứng dụng Shingling, Universal Hashing, MinHash, LSH, SimHash, Bloom Filter, Winnowing, PPJoin, DSU &amp; Lean 4</div>
  </div>

  <div class="meta">
    <div><strong>Học phần:</strong> Toán rời rạc (Discrete Mathematics) — Mức độ: ★★★★ (Rất khó)</div>
    <div><strong>Thành viên thực hiện:</strong></div>
    <div>&nbsp;&nbsp;• Member 1: Mô hình toán học &amp; Kiểm chứng hình thức Lean 4 (<code>dedup/</code>, <code>lean/DedupCore/</code>)</div>
    <div>&nbsp;&nbsp;• Member 2 (Quang): Thuật toán lõi, Tối ưu hiệu năng &amp; Backend API (<code>core/</code>, <code>src/</code>, <code>api/</code>)</div>
    <div>&nbsp;&nbsp;• Member 4 (Phong): Giao diện Streamlit, Thực nghiệm &amp; Đảm bảo chất lượng QA (<code>app.py</code>, <code>dupdetect/</code>)</div>
    <div><strong>Công nghệ:</strong> Python 3.12, FastAPI, Streamlit, Hypothesis, Pytest, Mypy, Docker, Lean 4 (v4.24.0 + Mathlib)</div>
  </div>

  <div class="footer">HÀ NỘI – THÁNG 12 NĂM 2026</div>
</div>

<!-- MỤC LỤC -->
<div class="toc">
  <h1 class="chapter">MỤC LỤC</h1>
  <div class="toc-row major"><span>CHƯƠNG 1. MỞ ĐẦU</span><span>1</span></div>
  <div class="toc-row"><span>1.1. Bài toán thực tiễn và động lực</span><span></span></div>
  <div class="toc-row"><span>1.2. Người dùng mục tiêu và yêu cầu chức năng (F1–F6)</span><span></span></div>
  <div class="toc-row"><span>1.3. Phạm vi, giới hạn của sản phẩm và đóng góp của nhóm</span><span></span></div>

  <div class="toc-row major"><span>CHƯƠNG 2. CƠ SỞ TOÁN HỌC</span><span></span></div>
  <div class="toc-row"><span>2.1. Tập hợp, k-Shingle và độ đo Jaccard (Mục 1.5, 1.6.6)</span><span></span></div>
  <div class="toc-row"><span>2.2. Quan hệ tương đương, bao đóng bắc cầu và phân hoạch (Mục 1.6.6)</span><span></span></div>
  <div class="toc-row"><span>2.3. Hàm băm phổ quát Carter–Wegman và Nguyên lý Dirichlet (Mục 1.7.5, 3.6.1)</span><span></span></div>
  <div class="toc-row"><span>2.4. MinHash, LSH Banding và Bất đẳng thức Hoeffding</span><span></span></div>
  <div class="toc-row"><span>2.5. Bộ lọc Bloom (Bloom Filter)</span><span></span></div>
  <div class="toc-row"><span>2.6. SimHash (Cosine), Winnowing (Code) và Hợp nhất nửa dàn</span><span></span></div>

  <div class="toc-row major"><span>CHƯƠNG 3. MÔ HÌNH HÓA</span><span></span></div>
  <div class="toc-row"><span>3.1. Phát biểu hình thức bài toán theo yêu cầu M1</span><span></span></div>
  <div class="toc-row"><span>3.2. Bảng ánh xạ đối tượng thực tiễn – đối tượng toán học</span><span></span></div>
  <div class="toc-row"><span>3.3. Ví dụ nhỏ tính tay đầy đủ</span><span></span></div>

  <div class="toc-row major"><span>CHƯƠNG 4. THUẬT TOÁN VÀ CHỨNG MINH</span><span></span></div>
  <div class="toc-row"><span>4.1. Chứng minh T1: MinHash, LSH S-Curve và cận Hoeffding</span><span></span></div>
  <div class="toc-row"><span>4.2. Chứng minh T2: Họ hàm băm phổ quát và tính min-wise</span><span></span></div>
  <div class="toc-row"><span>4.3. Chứng minh T3: Bộ lọc Bloom và Nguyên lý Dirichlet</span><span></span></div>
  <div class="toc-row"><span>4.4. Chứng minh T4: Union-Find (DSU) và bao đóng tương đương</span><span></span></div>
  <div class="toc-row"><span>4.5. Chứng minh T5: SimHash và Winnowing</span><span></span></div>
  <div class="toc-row"><span>4.6. Chứng minh T6: Nối tập chính xác PPJoin (Xiao et al., 2008)</span><span></span></div>
  <div class="toc-row"><span>4.7. Phân tích độ phức tạp (M3), cận dưới (M7) và so sánh phương án</span><span></span></div>
  <div class="toc-row"><span>4.8. Kiểm chứng hình thức bằng Lean 4 (M6)</span><span></span></div>

  <div class="toc-row major"><span>CHƯƠNG 5. THIẾT KẾ VÀ CÀI ĐẶT PHẦN MỀM</span><span></span></div>
  <div class="toc-row"><span>5.1. Kiến trúc 3 tầng và cấu trúc thư mục</span><span></span></div>
  <div class="toc-row"><span>5.2. Mô hình dữ liệu và các quyết định kỹ thuật</span><span></span></div>
  <div class="toc-row"><span>5.3. Thiết kế REST API (FastAPI) và giao diện Streamlit (F1–F6)</span><span></span></div>
  <div class="toc-row"><span>5.4. Đóng gói Docker và quy trình CI/CD</span><span></span></div>

  <div class="toc-row major"><span>CHƯƠNG 6. KIỂM THỬ VÀ THỰC NGHIỆM</span><span></span></div>
  <div class="toc-row"><span>6.1. Chiến lược kiểm thử đa tầng (Unit, Hypothesis, Integration, Mutation)</span><span></span></div>
  <div class="toc-row"><span>6.2. Thiết kế thực nghiệm, cấu hình máy và chỉ số đánh giá</span><span></span></div>
  <div class="toc-row"><span>6.3. Kết quả Benchmark Pipeline, Tối ưu hóa (R8) và Kiểm chứng N3 (10^6 phần tử)</span><span></span></div>

  <div class="toc-row major"><span>CHƯƠNG 7. THẢO LUẬN</span><span></span></div>
  <div class="toc-row"><span>7.1. Diễn giải kết quả theo ba loại M5</span><span></span></div>
  <div class="toc-row"><span>7.2. Hạn chế và rủi ro khi áp dụng thực tế</span><span></span></div>

  <div class="toc-row major"><span>CHƯƠNG 8. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN</span><span></span></div>
  <div class="toc-row major"><span>TÀI LIỆU THAM KHẢO (IEEE)</span><span></span></div>
  <div class="toc-row major"><span>PHỤ LỤC A. HƯỚNG DẪN SỬ DỤNG &amp; MÃ NGUỒN TIÊU BIỂU</span><span></span></div>
  <div class="toc-row major"><span>PHỤ LỤC B. BẢNG PHÂN CÔNG CÔNG VIỆC NHÓM</span><span></span></div>
  <div class="toc-row major"><span>PHỤ LỤC C. KHAI BÁO SỬ DỤNG CÔNG CỤ TRÍ TUỆ NHÂN TẠO</span><span></span></div>
</div>

<!-- CHƯƠNG 1 -->
<div class="page-break"></div>
<h1 class="chapter">CHƯƠNG 1. MỞ ĐẦU</h1>

<h2>1.1. Bài toán thực tiễn và động lực</h2>
<p>
  Trong các hệ thống thông tin hiện đại như kho lưu trữ luận văn đại học, cơ sở dữ liệu khách hàng (CRM), hệ thống tổng hợp tin tức và nền tảng chấm bài lập trình trực tuyến, dữ liệu trùng lặp hoặc gần trùng lặp (near-duplicate) xuất hiện với tần suất rất cao. Các nguyên nhân phổ biến bao gồm việc nhập liệu lặp lại có sai khác nhỏ về dấu câu/chính tả, trích dẫn hoặc sao chép một phần tài liệu, đồng bộ hóa từ nhiều nguồn dữ liệu không đồng nhất, hoặc hành vi đổi tên biến và bình luận trong mã nguồn bài tập lập trình.
</p>
<p>
  Nếu giải quyết bằng cách so sánh từng cặp một trên tập <em>N</em> tài liệu, hệ thống phải thực hiện <em>N(N − 1)/2 = Θ(N²)</em> phép so sánh. Khi <em>N</em> đạt quy mô hàng trăm nghìn đến hàng triệu bản ghi, chi phí tính toán bậc hai là hoàn toàn không khả thi. Động lực của đề tài <strong>DupDetect</strong> là xây dựng một nền tảng hoàn chỉnh từ mô hình toán học rời rạc đến sản phẩm phần mềm, sử dụng các thuật toán băm xác suất (<em>MinHash</em>, <em>LSH</em>, <em>SimHash</em>, <em>Bloom Filter</em>), kỹ thuật cắt tỉa chính xác (<em>PPJoin</em>, <em>Blocking</em>), vân tay mã nguồn (<em>Winnowing</em>) và cấu trúc hợp nhất lớp tương đương (<em>Disjoint Set Union</em>) để giảm độ phức tạp thực tế về gần tuyến tính.
</p>

<h2>1.2. Người dùng mục tiêu và yêu cầu chức năng (F1–F6)</h2>
<p>Sản phẩm hướng tới bốn nhóm người dùng chính: (1) giảng viên/cán bộ khảo thí kiểm tra đạo văn văn bản và mã nguồn; (2) kỹ sư dữ liệu cần khử trùng lặp và hợp nhất bản ghi khách hàng; (3) quản trị viên thư viện số cần truy vấn nhanh tài liệu tương tự; và (4) sinh viên/nghiên cứu viên học tập và thực nghiệm các thuật toán toán rời rạc.</p>
<p>Hệ thống đáp ứng đầy đủ 6 nhóm yêu cầu chức năng bắt buộc của Đề tài 06:</p>
<ul>
  <li><strong>F1:</strong> Tải lên kho tài liệu (CSV, JSON, JSONL) hoặc bảng bản ghi có cấu trúc (họ tên, địa chỉ, số điện thoại); chuẩn hóa văn bản tiếng Việt Unicode NFC/NFD.</li>
  <li><strong>F2:</strong> Truy vấn tìm các tài liệu tương tự với một văn bản đầu vào theo ngưỡng <em>τ</em> do người dùng chọn, hỗ trợ cả độ đo Jaccard (MinHash) và Cosin (SimHash).</li>
  <li><strong>F3:</strong> Gom cụm toàn bộ kho dữ liệu; hiển thị danh sách từng cụm, chỉ ra cặp có độ tương tự thấp nhất trong cụm và đề xuất bản ghi đại diện.</li>
  <li><strong>F4:</strong> Kiểm tra nhanh sự tồn tại của một phần tử trong kho bằng bộ lọc Bloom (Bloom Filter) kèm thống kê kích thước bit và tỉ lệ dương tính giả lý thuyết.</li>
  <li><strong>F5:</strong> Kiểm tra trùng lặp bài tập lập trình (Python, C, C++): chuẩn hóa mã nguồn thành chuỗi token (loại bỏ chú thích, chuẩn hóa tên định danh và hằng số), trích xuất vân tay bằng thuật toán Winnowing.</li>
  <li><strong>F6:</strong> Giao diện web tương tác hiển thị hai tài liệu hoặc hai bài nộp mã nguồn cạnh nhau, tự động tô sáng phần nội dung/token trùng khớp.</li>
</ul>

<h2>1.3. Phạm vi, giới hạn của sản phẩm và đóng góp của nhóm</h2>
<p>
  <strong>Phạm vi:</strong> Hệ thống được thiết kế theo kiến trúc tách lớp 3 tầng hoàn chỉnh gồm thư viện lõi thuần Python 3.11+ (<code>core/</code>, <code>src/</code>, <code>dedup/</code>), lớp dịch vụ REST API với FastAPI (<code>api/</code>), và giao diện người dùng tương tác với Streamlit (<code>app.py</code>). Toàn bộ mô hình toán học cốt lõi được kiểm chứng bằng bộ kiểm thử tự động (146 test cases, độ phủ nhánh &gt; 95%) và trợ lý chứng minh hình thức Lean 4 (v4.24.0 + Mathlib).
</p>
<p>
  <strong>Giới hạn:</strong> Lớp lưu trữ mặc định của API vận hành trong bộ nhớ (in-memory) phục vụ demo và đánh giá thuật toán; chưa tích hợp bộ nhớ ngoài phân tán cho quy mô hàng chục triệu tài liệu trong một máy đơn lẻ. Đối với bài toán F5, trình phân tích từ vựng xử lý mức token ngữ pháp (không dựng cây cú pháp trừu tượng AST đầy đủ cho mọi biến thể C++ hiện đại).
</p>
<p>
  <strong>Đóng góp của nhóm:</strong> Nhóm đã hoàn thành đầy đủ bộ lõi thuật toán tự cài đặt (không gọi thư viện ngoài cho lõi), bổ sung thuật toán nối tập chính xác <code>PPJoin</code> (T6) làm oracle, kiểm chứng hình thức không <code>sorry</code> trên Lean 4, thực hiện profiling &amp; tối ưu bộ nhớ (giảm 34.6% peak memory) và kiểm chứng thực nghiệm Bloom Filter ở quy mô <em>n = 10⁶</em> phần tử.
</p>

<!-- CHƯƠNG 2 -->
<div class="page-break"></div>
<h1 class="chapter">CHƯƠNG 2. CƠ SỞ TOÁN HỌC</h1>

<h2>2.1. Tập hợp, <em>k</em>-Shingle và độ đo Jaccard (Mục 1.5, 1.6.6)</h2>
<p>Theo giáo trình <em>Toán rời rạc</em> (Mục 1.5 về Tập hợp và phép toán), mỗi tài liệu <em>d</em> sau khi chuẩn hóa được ánh xạ thành một tập hợp hữu hạn các <em>k</em>-shingle ký tự hoặc từ liên tiếp:</p>
<div class="math-box">
  S<sub>k</sub>(d) = { (w<sub>i</sub>, w<sub>i+1</sub>, …, w<sub>i+k−1</sub>) | 1 ≤ i ≤ n − k + 1 } ⊆ Σ<sup>k</sup>
</div>
<p>Độ tương đồng Jaccard và khoảng cách Jaccard giữa hai tập hợp hữu hạn <em>A, B</em> được định nghĩa là:</p>
<div class="math-box">
  J(A, B) = |A ∩ B| / |A ∪ B|,&nbsp;&nbsp;&nbsp;&nbsp;d<sub>J</sub>(A, B) = 1 − J(A, B) = |A Δ B| / |A ∪ B|
</div>
<p>Quy ước <em>J(∅, ∅) = 1</em> (tương ứng <em>d<sub>J</sub>(∅, ∅) = 0</em>) trong mô hình lý thuyết để bảo toàn tính phản xạ. Khoảng cách <em>d<sub>J</sub></em> là một <strong>metric</strong> trên không gian 𝒫<sub>fin</sub>(Σ<sup>k</sup>) và là một giả metric (pseudometric) trên tập tài liệu <em>D</em>.</p>

<h2>2.2. Quan hệ tương đương, bao đóng bắc cầu và phân hoạch (Mục 1.6.6)</h2>
<p>Theo Mục 1.6.6 của giáo trình, quan hệ hai ngôi <em>R</em> trên tập <em>D</em> là quan hệ tương đương nếu thỏa mãn ba tính chất: phản xạ, đối xứng và bắc cầu. Quan hệ “gần trùng lặp” <em>A ~<sub>τ</sub> B ⇔ J(A, B) ≥ τ</em> thỏa mãn phản xạ và đối xứng, nhưng <strong>không bắc cầu</strong>. Phản ví dụ (với <em>τ = 2/3</em>, hay <em>d<sub>J</sub> ≤ 1/3</em>):</p>
<div class="math-box">
  A = {1, 2},&nbsp;&nbsp;B = {1, 2, 3},&nbsp;&nbsp;C = {2, 3} ⇒ J(A, B) = 2/3 ≥ 2/3,&nbsp;&nbsp;J(B, C) = 2/3 ≥ 2/3,&nbsp;&nbsp;nhưng J(A, C) = 1/2 &lt; 2/3.
</div>
<p>Do đó, để phân hoạch tập tài liệu thành các cụm rời nhau, hệ thống lấy <strong>bao đóng phản xạ – đối xứng – bắc cầu</strong> <em>≈<sub>τ</sub></em> của <em>~<sub>τ</sub></em>, tương ứng với các thành phần liên thông của đồ thị vô hướng <em>G = (D, ~<sub>τ</sub>)</em>.</p>

<h2>2.3. Hàm băm phổ quát Carter–Wegman và Nguyên lý Dirichlet (Mục 1.7.5, 3.6.1)</h2>
<p>Theo Mục 1.7.5 (Hàm băm) và công trình của Carter &amp; Wegman (1979), họ hàm ℋ gồm các hàm từ tập khóa <em>U</em> vào <em>{0, …, M − 1}</em> được gọi là <strong>họ hàm băm phổ quát</strong> (universal family) nếu với mọi cặp khóa phân biệt <em>x ≠ y ∈ U</em>:</p>
<div class="math-box">
  Pr<sub>h∈ℋ</sub>[ h(x) = h(y) ] ≤ 1 / M.
</div>
<p>Một cấu trúc kinh điển trên trường hữu hạn ℤ<sub>p</sub> (với <em>p</em> nguyên tố, <em>p ≥ |U|</em>) là:</p>
<div class="math-box">
  h<sub>a,b</sub>(x) = ((a · x + b) mod p) mod M,&nbsp;&nbsp;&nbsp;&nbsp;a ∈ {1, …, p − 1},&nbsp;&nbsp;b ∈ {0, …, p − 1}.
</div>
<p>Trong dự án, hệ thống chọn số nguyên tố Mersenne <em>p = 2⁶¹ − 1</em>. Bên cạnh đó, theo <strong>Nguyên lý Dirichlet (Pigeonhole Principle)</strong> (Mục 3.6.1), khi ánh xạ tập vũ trụ có kích thước <em>|U| &gt; M</em> vào <em>M</em> ô nhớ, chắc chắn tồn tại ít nhất <em>⌈|U|/M⌉</em> phần tử rơi vào cùng một ô; tức là va chạm băm là không thể tránh khỏi về mặt toán học.</p>

<h2>2.4. MinHash, LSH Banding và Bất đẳng thức Hoeffding</h2>
<p>MinHash (Broder, 1997) sử dụng <em>m</em> hoán vị min-wise độc lập để nén tập hợp bất kỳ thành chữ ký độ dài cố định <em>m</em>. Kỹ thuật LSH Banding chia chữ ký thành <em>b</em> dải (bands), mỗi dải <em>r</em> hàng (<em>m = b · r</em>), tạo thành bộ lọc ứng viên theo đường cong chữ S:</p>
<div class="math-box">
  P(s) = 1 − (1 − s<sup>r</sup>)<sup>b</sup>,&nbsp;&nbsp;&nbsp;&nbsp;điểm uốn xấp xỉ: t ≈ (1 / b)<sup>1/r</sup>.
</div>
<p>Bất đẳng thức Hoeffding cung cấp cận xác suất tập trung cho ước lượng trung bình của <em>m</em> biến ngẫu nhiên Bernoulli độc lập <em>X<sub>i</sub> ∈ {0, 1}</em> có kỳ vọng <em>J</em>:</p>
<div class="math-box">
  Pr[ |Ĵ − J| ≥ ε ] ≤ 2 · exp(−2 m ε²).
</div>

<h2>2.5. Bộ lọc Bloom (Bloom Filter)</h2>
<p>Bộ lọc Bloom (Bloom, 1970) biểu diễn một tập <em>S</em> gồm <em>n</em> phần tử bằng mảng <em>m</em> bit (khởi tạo 0) và <em>k</em> hàm băm độc lập <em>h₁, …, h<sub>k</sub> : U → {0, …, m − 1}</em>. Phép chèn bật các bit tại vị trí <em>h₁(x), …, h<sub>k</sub>(x)</em> lên 1. Phép kiểm tra trả về <code>True</code> nếu tất cả <em>k</em> bit đều bằng 1 (có thể dương tính giả, không bao giờ âm tính giả).</p>

<h2>2.6. SimHash (Cosine), Winnowing (Code) và Hợp nhất nửa dàn</h2>
<ul>
  <li><strong>SimHash (Charikar, 2002):</strong> Ánh xạ vectơ đặc trưng <em>u ∈ ℝ<sup>d</sup></em> thành chữ ký 64-bit qua dấu của tích vô hướng với các vectơ ngẫu nhiên chuẩn hóa, bảo toàn góc <em>θ(u, v)</em>.</li>
  <li><strong>Winnowing (Schleimer et al., 2003):</strong> Trượt cửa sổ kích thước <em>w</em> trên dãy mã băm các <em>k</em>-gram token, chọn giá trị nhỏ nhất (ưu tiên bên phải nhất khi bằng nhau) làm vân tay tài liệu.</li>
  <li><strong>Hợp nhất nửa dàn (Semilattice Merge):</strong> Biểu diễn mỗi tài liệu thành ánh xạ từ đoạn chuẩn hóa tới cặp <code>(vị_trí, đoạn_gốc)</code>. Phép hợp nhất <em>⊔</em> lấy giá trị nhỏ nhất theo thứ tự từ điển cho các khóa trùng, thỏa mãn tính giao hoán, kết hợp và lũy đẳng.</li>
</ul>

<!-- CHƯƠNG 3 -->
<div class="page-break"></div>
<h1 class="chapter">CHƯƠNG 3. MÔ HÌNH HÓA</h1>

<h2>3.1. Phát biểu hình thức bài toán theo yêu cầu M1</h2>
<p>Cho tập đầu vào là kho tài liệu hoặc bảng bản ghi có cấu trúc <em>D = {d₁, d₂, …, d<sub>N</sub>}</em>, cùng các tham số cấu hình:</p>
<ul>
  <li><strong>Đầu vào (Input):</strong> Tập tài liệu <em>D</em>; kích thước shingle <em>k ∈ ℤ⁺</em>; ngưỡng tương đồng <em>τ ∈ (0, 1]</em>; tham số MinHash/LSH <em>(m, b, r)</em> thỏa <em>m = b · r</em>; tham số Bloom Filter <em>(m<sub>bf</sub>, k<sub>bf</sub>)</em>; tham số Winnowing <em>(k<sub>code</sub>, w)</em>.</li>
  <li><strong>Biến quyết định &amp; Ánh xạ trung gian:</strong>
    <ul>
      <li>Hàm chuẩn hóa <em>ν : D → D</em> thỏa <em>ν(ν(d)) = ν(d)</em>.</li>
      <li>Hàm trích xuất shingle <em>S : D → 𝒫<sub>fin</sub>(Σ<sup>k</sup>)</em>.</li>
      <li>Ma trận chữ ký MinHash <em>M ∈ ℤ<sup>N×m</sup></em>.</li>
      <li>Quan hệ ứng viên <em>C ⊆ D × D</em> sinh bởi LSH hoặc PPJoin.</li>
      <li>Biến chỉ thị cặp trùng <em>y<sub>ij</sub> ∈ {0, 1}</em> với <em>y<sub>ij</sub> = 1 ⇔ J(S(d<sub>i</sub>), S(d<sub>j</sub>)) ≥ τ</em>.</li>
    </ul>
  </li>
  <li><strong>Đầu ra (Output):</strong> (i) Tập các cặp trùng <em>P = {(i, j, J<sub>ij</sub>) | i &lt; j, y<sub>ij</sub> = 1}</em>; (ii) Phân hoạch <em>D / ≈<sub>τ</sub> = {G₁, …, G<sub>c</sub>}</em> kèm bản ghi đại diện <em>rep(G<sub>q</sub>)</em> và cặp có độ tương tự nhỏ nhất trong <em>G<sub>q</sub></em>; (iii) Kết quả kiểm tra phần tử Bloom Filter; (iv) Danh sách vân tay trùng cho mã nguồn.</li>
  <li><strong>Ràng buộc:</strong> Mọi cặp thuộc tập ứng viên <em>C</em> phải được xác minh lại bằng Jaccard chính xác trước khi đưa vào đồ thị hợp nhất để đảm bảo không có dương tính giả khi kết cụm.</li>
</ul>

<h2>3.2. Bảng ánh xạ đối tượng thực tiễn – đối tượng toán học</h2>
<table>
  <thead>
    <tr>
      <th>Đối tượng thực tiễn</th>
      <th>Đối tượng toán học tương ứng</th>
      <th>Ký hiệu &amp; Miền giá trị</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>Văn bản tiếng Việt / Bản ghi khách hàng</td>
      <td>Chuỗi Unicode đã chuẩn hóa NFC, chữ thường</td>
      <td><em>d ∈ D</em>, <em>ν(d) ∈ Σ*</em></td>
    </tr>
    <tr>
      <td>Đặc trưng nội dung tài liệu</td>
      <td>Tập hợp hữu hạn các <em>k</em>-shingle</td>
      <td><em>S(d) ∈ 𝒫<sub>fin</sub>(Σ<sup>k</sup>)</em></td>
    </tr>
    <tr>
      <td>Mức độ giống nhau giữa hai tài liệu</td>
      <td>Độ đo Jaccard / Khoảng cách metric <em>d<sub>J</sub></em></td>
      <td><em>J(A, B) ∈ [0, 1]</em></td>
    </tr>
    <tr>
      <td>Chữ ký nén tài liệu</td>
      <td>Vectơ <em>m</em> cực tiểu dưới họ hàm băm</td>
      <td><code>sig(d) ∈ {0, …, p−1}<sup>m</sup></code></td>
    </tr>
    <tr>
      <td>Nhóm các bản sao trùng lặp</td>
      <td>Lớp tương đương thuộc phân hoạch <em>D / ≈<sub>τ</sub></em></td>
      <td><em>G<sub>q</sub> ⊆ D</em></td>
    </tr>
    <tr>
      <td>Bộ lọc kiểm tra nhanh tồn tại</td>
      <td>Mảng bit độ dài <em>m<sub>bf</sub></em> với <em>k<sub>bf</sub></em> hàm băm</td>
      <td><em>B ∈ {0, 1}<sup>m<sub>bf</sub></sup></em></td>
    </tr>
    <tr>
      <td>Mã nguồn bài tập lập trình</td>
      <td>Dãy token chuẩn hóa &amp; tập vân tay Winnowing</td>
      <td><em>FP(P) ⊆ ℤ₆₄ × ℕ</em></td>
    </tr>
  </tbody>
</table>

<h2>3.3. Ví dụ nhỏ tính tay đầy đủ</h2>
<p>Xét 3 văn bản ngắn với <em>k = 2</em> (2-word shingle) và ngưỡng <em>τ = 0.5</em>:</p>
<ul>
  <li><em>d₁</em> = "Toán rời rạc Việt Nhật" → <em>ν(d₁)</em> = "toán rời rạc việt nhật" → <em>S(d₁)</em> = {"toán rời", "rời rạc", "rạc việt", "việt nhật"} (4 shingle).</li>
  <li><em>d₂</em> = "Toán rời rạc Đại học Việt Nhật" → <em>S(d₂)</em> = {"toán rời", "rời rạc", "rạc đại", "đại học", "học việt", "việt nhật"} (6 shingle).</li>
  <li><em>d₃</em> = "Cơ sở dữ liệu phân tán" → <em>S(d₃)</em> = {"cơ sở", "sở dữ", "dữ liệu", "liệu phân", "phân tán"} (5 shingle).</li>
</ul>
<p>Tính toán độ tương đồng từng cặp:</p>
<ul>
  <li><em>S(d₁) ∩ S(d₂)</em> = {"toán rời", "rời rạc", "việt nhật"} (3 phần tử); <em>|S(d₁) ∪ S(d₂)|</em> = 4 + 6 − 3 = 7 ⇒ <strong>J(d₁, d₂) = 3/7 ≈ 0.4286 &lt; 0.5</strong>.</li>
  <li>Nếu giảm ngưỡng xuống <em>τ = 0.4</em>: cặp <em>(d₁, d₂)</em> đạt ngưỡng và được DSU gom thành cụm <em>{d₁, d₂}</em>, bản ghi đại diện đề xuất là <em>d₁</em>, cặp tương tự thấp nhất trong cụm là <em>(d₁, d₂)</em> với điểm 0.4286; <em>d₃</em> nằm ở cụm riêng <em>{d₃}</em>.</li>
</ul>

<!-- CHƯƠNG 4 -->
<div class="page-break"></div>
<h1 class="chapter">CHƯƠNG 4. THUẬT TOÁN VÀ CHỨNG MINH</h1>

<h2>4.1. Chứng minh T1: MinHash, LSH S-Curve và cận Hoeffding</h2>
<div class="theorem">
  <strong>Định lý T1 (Broder, 1997):</strong> Cho <em>π</em> là một hoán vị ngẫu nhiên đều trên vũ trụ <em>U</em> và <em>h<sub>π</sub>(A) = min<sub>x∈A</sub> π(x)</em>. Khi đó với mọi hai tập khác rỗng <em>A, B ⊆ U</em>: <code>Pr[h<sub>π</sub>(A) = h<sub>π</sub>(B)] = J(A, B)</code>.
</div>
<div class="proof">
  <strong>Chứng minh:</strong> Xét tập hợp <em>A ∪ B</em>. Gọi <em>x* = arg min<sub>x ∈ A∪B</sub> π(x)</em> là phần tử có thứ tự nhỏ nhất trong <em>A ∪ B</em> dưới hoán vị <em>π</em>. Vì <em>π</em> phân bố đều trên tất cả các hoán vị của <em>U</em>, mỗi phần tử trong <em>A ∪ B</em> có xác suất làm <em>x*</em> như nhau và bằng <code>1 / |A ∪ B|</code>. Quan sát rằng <em>h<sub>π</sub>(A) = h<sub>π</sub>(B)</em> xảy ra khi và chỉ khi <em>x* ∈ A ∩ B</em> (nếu <em>x* ∈ A \ B</em> thì <em>h<sub>π</sub>(A) = π(x*) &lt; h<sub>π</sub>(B)</em>). Do đó, <code>Pr[h<sub>π</sub>(A) = h<sub>π</sub>(B)] = |A ∩ B| / |A ∪ B| = J(A, B)</code>. ∎
</div>
<p><strong>Xác suất ứng viên LSH:</strong> Với chữ ký gồm <em>b</em> dải, mỗi dải <em>r</em> hàng, xác suất hai tài liệu có độ tương đồng <em>s</em> trùng toàn bộ 1 dải là <em>s<sup>r</sup></em>. Xác suất không trùng dải nào trong <em>b</em> dải độc lập là <em>(1 − s<sup>r</sup>)<sup>b</sup></em>. Vậy xác suất trở thành ứng viên là <code>1 − (1 − s<sup>r</sup>)<sup>b</sup></code>.</p>
<p><strong>Cận Hoeffding:</strong> Đặt <em>X<sub>i</sub> = <strong>1</strong>[h<sub>i</sub>(A) = h<sub>i</sub>(B)] ∈ {0, 1}</em> với <em>E[X<sub>i</sub>] = J</em> và <em>Ĵ = (1/m)∑X<sub>i</sub></em>. Theo bất đẳng thức Hoeffding cho tổng các biến ngẫu nhiên bị chặn trong <em>[0, 1]</em>, ta có ngay <code>Pr[|Ĵ − J| ≥ ε] ≤ 2·exp(−2mε²)</code>. Ví dụ với <em>m = 128</em>, xác suất sai lệch quá <em>ε = 0.1</em> bị chặn bởi <code>2·exp(−2.56) ≈ 0.155</code>.</p>

<h2>4.2. Chứng minh T2: Họ hàm băm phổ quát và tính min-wise</h2>
<div class="theorem">
  <strong>Định lý T2 (Carter &amp; Wegman, 1979):</strong> Với <em>p</em> nguyên tố, họ hàm <em>h<sub>a,b</sub>(x) = ((ax + b) mod p) mod M</em> với <em>a ∈ {1, …, p − 1}, b ∈ {0, …, p − 1}</em> là họ hàm băm phổ quát.
</div>
<div class="proof">
  <strong>Chứng minh:</strong> Lấy hai phần tử phân biệt <em>x₁ ≠ x₂ ∈ ℤ<sub>p</sub></em>. Xét hệ phương trình đồng dư trên trường ℤ<sub>p</sub>: <code>ax₁ + b ≡ r (mod p)</code> và <code>ax₂ + b ≡ s (mod p)</code>. Vì <em>x₁ − x₂ ≠ 0 (mod p)</em> và ℤ<sub>p</sub> là một trường, với mỗi cặp <em>(r, s)</em> có duy nhất một nghiệm <code>a = (r − s)(x₁ − x₂)⁻¹ mod p</code> và <code>b = (r − ax₁) mod p</code>. Khi <em>r ≠ s</em>, ta thu được <em>a ≠ 0</em>. Tổng số cặp <em>(r, s)</em> có <em>r ≠ s</em> là <em>p(p − 1)</em>, tương ứng 1–1 với tất cả <em>p(p − 1)</em> cặp <em>(a, b)</em> hợp lệ. Trong số đó, số cặp <em>(r, s)</em> thỏa <em>r ≡ s (mod M)</em> với <em>r ≠ s</em> không vượt quá <em>p · ⌊(p − 1)/M⌋ ≤ p(p − 1)/M</em>. Chia cho <em>p(p − 1)</em>, xác suất va chạm không vượt quá <code>1 / M</code>. ∎
</div>
<p><strong>Tại sao tính phổ quát không kéo theo tính min-wise?</strong> MinHash đòi hỏi họ hàm phải <em>min-wise independent</em>: với mọi tập <em>X</em> và mọi <em>x ∈ X</em>, <code>Pr[h(x) = min h(X)] = 1/|X|</code>. Họ hàm tuyến tính <em>(ax + b) mod p</em> chỉ đảm bảo tính độc lập từng cặp (2-universal), không đảm bảo độc lập <em>k</em>-chiều với <em>k = |X|</em> lớn (Broder et al., 2000). Do đó trong thực nghiệm có thể tồn tại độ lệch nhỏ giữa <em>Ĵ</em> và <em>J</em>; dự án đã kiểm chứng độ lệch này qua thực nghiệm và kiểm thử Monte Carlo.</p>

<h2>4.3. Chứng minh T3: Bộ lọc Bloom và Nguyên lý Dirichlet</h2>
<div class="proof">
  <strong>Chứng minh tính chất Bloom Filter:</strong>
  (1) <em>Không có âm tính giả:</em> Nếu <em>x ∈ S</em>, khi chèn tất cả <em>k</em> vị trí <em>h₁(x), …, h<sub>k</sub>(x)</em> đã được đặt thành 1 và không bao giờ bị xóa về 0, nên phép truy vấn luôn trả về <code>True</code>.<br/>
  (2) <em>Xác suất dương tính giả:</em> Giả sử hàm băm phân bố đều độc lập trên <em>m</em> bit. Sau khi chèn <em>n</em> phần tử (tổng <em>kn</em> lần bật bit), xác suất một bit cố định vẫn bằng 0 là <code>(1 − 1/m)<sup>kn</sup> ≈ e<sup>−kn/m</sup></code>. Do đó xác suất một phần tử <em>y ∉ S</em> có cả <em>k</em> bit đều bằng 1 xấp xỉ: <code>p(k) ≈ (1 − e<sup>−kn/m</sup>)<sup>k</sup></code>.<br/>
  (3) <em>Giá trị k tối ưu:</em> Lấy logarit tự nhiên <code>ln p(k) = k · ln(1 − e<sup>−kn/m</sup>)</code>. Đặt <em>q = e<sup>−kn/m</sup></em>, ta cực tiểu hóa <code>−(m/n) · ln(q) · ln(1 − q)</code>. Do tính đối xứng của <em>q</em> và <em>1 − q</em>, cực trị đạt được khi <em>q = 1/2</em>, tức là <code>e<sup>−kn/m</sup> = 1/2 ⇔ k = (m / n) · ln 2</code>. ∎
</div>

<h2>4.4. Chứng minh T4: Union-Find (DSU) và bao đóng tương đương</h2>
<p>Cấu trúc DSU trong <code>src/algorithms/dsu.py</code> và <code>core/union_find.py</code> duy trì một rừng các cây có gốc, trong đó mỗi cây biểu diễn một lớp tương đương. Khi thực hiện <code>union(u, v)</code> cho mọi cặp <em>(u, v) ∈ E</em>:</p>
<ul>
  <li><strong>Tính phản xạ:</strong> Mọi <em>u</em> đều có <code>find(u) = find(u)</code>.</li>
  <li><strong>Tính đối xứng &amp; bắc cầu:</strong> Nếu <code>find(u) = find(v)</code> và <code>find(v) = find(w)</code> thì <code>find(u) = find(w)</code>. Mọi cạnh nối hai cây sẽ hợp nhất hai thành phần liên thông làm một.</li>
  <li><strong>Tính tối tiểu:</strong> Mọi quan hệ tương đương <em>R*</em> chứa <em>E</em> đều phải chứa toàn bộ các cặp nằm trong cùng thành phần liên thông của đồ thị <em>(V, E)</em>, nên phân hoạch của DSU chính là quan hệ tương đương nhỏ nhất chứa <em>E</em> (ứng viên M6).</li>
  <li><strong>Độ phức tạp khấu hao:</strong> Kết hợp Path Compression và Union by Rank cho chi phí <em>O(m · α(n))</em> (Tarjan, 1975) — chặt hơn cận <em>O(m log* n)</em> của Hopcroft &amp; Ullman (1973).</li>
</ul>

<h2>4.5. Chứng minh T5: SimHash và Winnowing</h2>
<ul>
  <li><strong>SimHash (Charikar, 2002):</strong> Với hai vectơ <em>u, v ∈ ℝ<sup>d</sup></em> có góc <em>θ(u, v)</em> và vectơ pháp tuyến ngẫu nhiên chuẩn <em>r ~ 𝒩(0, I<sub>d</sub>)</em>, mặt phẳng siêu phẳng vuông góc với <em>r</em> cắt hai vectơ khi và chỉ khi <em>r</em> nằm trong hai góc đối đỉnh có tổng độ lớn <em>2θ</em> trên vòng tròn <em>2π</em>. Do phân bố chuẩn đối xứng cầu, xác suất <code>sign(r·u) ≠ sign(r·v)</code> bằng <code>θ(u, v) / π</code>, suy ra <code>Pr[h<sub>r</sub>(u) = h<sub>r</sub>(v)] = 1 − θ(u, v) / π</code>.</li>
  <li><strong>Winnowing (Schleimer et al., 2003):</strong> Với độ dài <em>k</em>-gram là <em>k</em> và kích thước cửa sổ là <em>w = t − k + 1</em>, mọi đoạn trùng dài ít nhất <em>t</em> token sẽ tạo ra ít nhất <em>t − k + 1 = w</em> mã băm liên tiếp giống nhau. Vì mọi cửa sổ độ dài <em>w</em> đều chứa ít nhất một phần tử được chọn làm vân tay (giá trị nhỏ nhất trong cửa sổ), dãy <em>w</em> mã băm giống nhau chắc chắn tạo thành ít nhất một cửa sổ trọn vẹn và sinh ra cùng một vân tay.</li>
</ul>

<h2>4.6. Chứng minh T6: Nối tập chính xác PPJoin (Xiao et al., 2008)</h2>
<div class="theorem">
  <strong>Định lý Prefix Filter (PPJoin):</strong> Cố định một thứ tự toàn cục trên tập vũ trụ token (ưu tiên sắp xếp theo tần suất xuất hiện tăng dần). Với hai tập khác rỗng <em>A</em> và <em>B</em>, nếu <em>J(A, B) ≥ τ</em> thì tiền tố độ dài <code>p(A) = |A| − ⌈τ |A|⌉ + 1</code> của <em>A</em> chắc chắn giao với tiền tố độ dài <code>p(B) = |B| − ⌈τ |B|⌉ + 1</code> của <em>B</em>.
</div>
<div class="proof">
  <strong>Chứng minh:</strong> Từ <code>J(A, B) = |A ∩ B| / |A ∪ B| ≥ τ</code> và <code>|A ∪ B| ≥ |A|</code>, ta suy ra cận dưới kích thước phần giao là <code>|A ∩ B| ≥ ⌈τ |A|⌉</code> (tương tự <code>|A ∩ B| ≥ ⌈τ |B|⌉</code>). Giả sử phản chứng rằng tiền tố của <em>A</em> (gồm <code>|A| − ⌈τ|A|⌉ + 1</code> phần tử đầu) và tiền tố của <em>B</em> rời nhau. Khi đó phần tử đầu tiên của <em>A ∩ B</em> phải nằm ở hậu tố của ít nhất một trong hai tập, kéo theo số phần tử tối đa có thể giao không vượt quá <code>|A| − (|A| − ⌈τ|A|⌉ + 1) = ⌈τ|A|⌉ − 1 &lt; ⌈τ|A|⌉</code>, mâu thuẫn! ∎
</div>
<p>Hơn nữa, khi duyệt đến vị trí <em>(p<sub>A</sub>, p<sub>B</sub>)</em> với số phần tử giao đã tích lũy là <em>c</em>, PPJoin áp dụng <strong>Positional Filter</strong>: nếu <code>c + min(|A| − p<sub>A</sub>, |B| − p<sub>B</sub>) &lt; ⌈(τ/(1+τ))(|A|+|B|)⌉</code> thì cắt tỉa ngay lập tức mà vẫn bảo toàn độ chính xác 100%.</p>

<h2>4.7. Phân tích độ phức tạp (M3), cận dưới (M7) và so sánh phương án</h2>
<table>
  <thead>
    <tr>
      <th>Thuật toán / Giai đoạn</th>
      <th>Thời gian (Worst-case)</th>
      <th>Không gian (Space)</th>
      <th>Nhận xét &amp; Cận dưới (M7)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>Brute-Force Exact Jaccard</td>
      <td><em>O(N² · S)</em></td>
      <td><em>O(N · S)</em></td>
      <td>Ω(N²) khi kiểm tra mọi cặp</td>
    </tr>
    <tr>
      <td>MinHash Signature</td>
      <td><em>O(N · S · m)</em></td>
      <td><em>O(N · m)</em></td>
      <td><em>array('Q')</em> giảm 78% bộ nhớ chữ ký</td>
    </tr>
    <tr>
      <td>LSH Banding (Index + Query)</td>
      <td><em>O(N · m)</em> + <em>O(C · S)</em></td>
      <td><em>O(N · b)</em></td>
      <td>Cặp ứng viên <em>C ≪ N²</em>; worst-case <em>C = Θ(N²)</em></td>
    </tr>
    <tr>
      <td>PPJoin (Exact Prefix + Positional)</td>
      <td><em>O(N · L<sub>pref</sub> + C<sub>pp</sub> · S)</em></td>
      <td><em>O(N · L<sub>pref</sub>)</em></td>
      <td>Chính xác 100%, dùng làm oracle đo recall LSH</td>
    </tr>
    <tr>
      <td>Bloom Filter (Insert / Query)</td>
      <td><em>O(k)</em> mỗi phần tử</td>
      <td><em>O(m<sub>bf</sub>)</em> bit</td>
      <td>Tiệm cận tối ưu theo cận dưới thông tin <em>n log₂(1/ε)</em> bit</td>
    </tr>
    <tr>
      <td>DSU (Path Compression + Rank)</td>
      <td><em>O((N + C) · α(N))</em></td>
      <td><em>O(N)</em></td>
      <td>Cận dưới Ω(α(N)) cho các cấu trúc con trỏ (Fredman &amp; Saks)</td>
    </tr>
  </tbody>
</table>

<h2>4.8. Kiểm chứng hình thức bằng Lean 4 (M6)</h2>
<p>
  Thay vì chỉ chứng minh trên giấy, nhóm đã hình thức hóa các định lý nền tảng bằng <strong>Lean 4 (v4.24.0 + Mathlib)</strong> tại <code>lean/DedupCore/Basic.lean</code>. Các định lý đã được máy kiểm tra hoàn chỉnh (<strong>0 <code>sorry</code></strong>, <code>lake build</code> thành công 7,353 jobs) bao gồm:
</p>
<ul>
  <li><strong>Tính metric của khoảng cách Jaccard (<code>jdist_nonneg</code>, <code>jdist_le_one</code>, <code>jdist_comm</code>, <code>jdist_eq_zero</code>, <code>jdist_triangle</code>):</strong> Chứng minh chặt chẽ bất đẳng thức tam giác <code>jdist A C ≤ jdist A B + jdist B C</code> trên kiểu <code>Finset α</code> và số hữu tỉ <code>ℚ</code>.</li>
  <li><strong>Phản ví dụ gần trùng không bắc cầu:</strong> Chứng minh tồn tại 3 tập hữu hạn vi phạm tính bắc cầu của quan hệ <code>~<sub>θ</sub></code>.</li>
  <li><strong>Bao đóng tương đương nhỏ nhất (ứng viên M6):</strong> Chứng minh bao đóng phản xạ–đối xứng–bắc cầu là quan hệ tương đương nhỏ nhất chứa quan hệ ban đầu.</li>
  <li><strong>Tính chất nửa dàn của phép hợp nhất tài liệu:</strong> Giao hoán, kết hợp và lũy đẳng.</li>
</ul>
<p><em>Khó khăn gặp phải khi hình thức hóa:</em> Trong Lean 4 / Mathlib, phép chia trên <code>ℚ</code> quy ước <code>0 / 0 = 0</code> đòi hỏi xử lý cẩn thận trường hợp <code>A ∪ C = ∅</code> khi chứng minh bất đẳng thức tam giác, cũng như ép kiểu tường minh từ <code>ℕ</code> sang <code>ℚ</code> (<code>exact_mod_cast</code>) khi thao tác với lực lượng tập hợp <code>Finset.card</code>.</p>

<!-- CHƯƠNG 5 -->
<div class="page-break"></div>
<h1 class="chapter">CHƯƠNG 5. THIẾT KẾ VÀ CÀI ĐẶT PHẦN MỀM</h1>

<h2>5.1. Kiến trúc 3 tầng và cấu trúc thư mục</h2>
<p>Tuân thủ yêu cầu R2, hệ thống tách biệt hoàn toàn giữa tầng thuật toán lõi (không phụ thuộc framework web), tầng REST API và tầng giao diện:</p>
<pre>dupdetect/
├── core/                  # bloom_filter.py, simhash.py, winnowing.py, ppjoin.py, text_utils.py, union_find.py
├── dedup/                 # Bản tham chiếu mô hình toán học M1-M4 (Member 1)
├── src/
│   ├── algorithms/        # shingling, minhash, lsh, levenshtein, jaro_winkler, blocking, dsu, pipeline
│   └── optimization/      # profiler.py (cProfile, tracemalloc) &amp; optimized.py (array('Q'), bytes keys)
├── api/                   # FastAPI REST endpoints (main.py, schemas.py, service.py)
├── dupdetect/             # Parser CSV/JSONL, benchmark, synthetic data, mutation testing (Member 4)
├── app.py                 # Giao diện Streamlit đầy đủ F1-F6, Benchmark R5/R8, QA
├── lean/                  # DedupCore.lean, DedupCore/Basic.lean, lakefile.toml (Mathlib v4.24.0)
├── tests/                 # 146 test cases (unit, property Hypothesis, API integration, benchmarks)
├── experiments/           # Script chạy demo, tạo biểu đồ SVG và kiểm chứng N3 (Bloom 10^6)
└── .github/workflows/     # CI/CD: flake8, mypy --strict, pytest --cov-fail-under=85, lake build</pre>

<h2>5.2. Mô hình dữ liệu và các quyết định kỹ thuật</h2>
<ul>
  <li><strong>Thuần Python 3.11+ cho lõi (R1):</strong> Toàn bộ thuật toán trong <code>core/</code>, <code>src/</code> và <code>dedup/</code> chỉ dùng thư viện chuẩn Python (<code>hashlib.blake2b</code>, <code>array</code>, <code>struct</code>, <code>tokenize</code>, <code>unicodedata</code>), bảo đảm tính minh bạch và tự kiểm soát từng phép toán.</li>
  <li><strong>Tính tất định xuyên tiến trình:</strong> Tránh sử dụng hàm <code>hash()</code> mặc định của Python (vốn bị ngẫu nhiên hóa bởi <code>PYTHONHASHSEED</code>); thay vào đó dùng <code>blake2b</code> 64-bit/128-bit kết hợp seed cố định.</li>
  <li><strong>Tối ưu cấu trúc dữ liệu (R8):</strong> Chuyển chữ ký MinHash từ <code>list[int]</code> sang <code>array('Q')</code> và khóa bucket LSH từ <code>tuple[int, ...]</code> sang <code>bytes</code> nhị phân, giúp giảm 34.6% peak memory ở <em>N = 1,000</em>.</li>
</ul>

<h2>5.3. Thiết kế REST API (FastAPI) và giao diện Streamlit (F1–F6)</h2>
<p>Tầng dịch vụ <code>api/main.py</code> cung cấp 8 endpoint chuẩn REST kèm Pydantic validation (trả về HTTP 422 chuẩn hóa khi đầu vào sai định dạng theo R6):</p>
<table>
  <thead>
    <tr><th>Endpoint</th><th>Yêu cầu</th><th>Thuật toán kết nối trong <code>api/service.py</code></th></tr>
  </thead>
  <tbody>
    <tr><td><code>POST /api/v1/documents/upload</code>, <code>/records/upload</code></td><td>F1</td><td><code>normalize_vietnamese</code>, <code>shingle_text</code>, nạp vào <code>BloomFilter</code></td></tr>
    <tr><td><code>POST /api/v1/query/similar</code></td><td>F2</td><td>Nhánh <code>minhash</code> (128-hash Jaccard), <code>simhash</code> (64-bit Cosine), <code>exact_jaccard</code></td></tr>
    <tr><td><code>POST /api/v1/cluster</code></td><td>F3</td><td><code>detect_duplicates</code> (MinHash+LSH+DSU), tính <code>min_pair</code> &amp; bản ghi đại diện</td></tr>
    <tr><td><code>POST /api/v1/bloom/check</code></td><td>F4</td><td><code>BloomFilter.contains()</code> + trả về <code>theoretical_fp_rate</code></td></tr>
    <tr><td><code>POST /api/v1/code/compare</code></td><td>F5</td><td><code>compare_code_sources</code> (Python/C/C++ tokenizer + Winnowing)</td></tr>
    <tr><td><code>GET /api/v1/compare</code></td><td>F6</td><td>Trả về độ tương đồng, văn bản chuẩn hóa và danh sách shingle chung</td></tr>
  </tbody>
</table>
<p>Giao diện web <code>app.py</code> (chạy tại <code>http://localhost:8501</code>) tổ chức thành 7 tab trực quan phục vụ đầy đủ F1–F6 (bao gồm tô sáng trực tiếp từ/token trùng khớp trên hai cột cạnh nhau), thực nghiệm R5/R8 và kiểm thử đột biến QA.</p>

<h2>5.4. Đóng gói Docker và quy trình CI/CD</h2>
<p>Hệ thống được đóng gói qua <code>Dockerfile</code> (image <code>python:3.11-slim</code>, tích hợp <code>HEALTHCHECK</code>) và <code>docker-compose.yml</code>. Pipeline GitHub Actions (<code>.github/workflows/ci.yml</code>) tự động chạy <code>flake8</code>, <code>mypy --strict</code>, <code>pytest --cov-fail-under=85</code> và <code>lake exe cache get &amp;&amp; lake build</code> trên mỗi Pull Request.</p>

<!-- CHƯƠNG 6 -->
<div class="page-break"></div>
<h1 class="chapter">CHƯƠNG 6. KIỂM THỬ VÀ THỰC NGHIỆM</h1>

<h2>6.1. Chiến lược kiểm thử đa tầng (R3)</h2>
<ul>
  <li><strong>Unit Tests:</strong> Kiểm tra từng hàm và điều kiện biên (tập rỗng, chuỗi 1 ký tự, ngưỡng 0/1, tham số âm).</li>
  <li><strong>Oracle / Differential Testing:</strong> Đối chứng trực tiếp <code>PPJoin</code> và <code>LSH</code> với <code>Brute-Force Exact Jaccard</code>.</li>
  <li><strong>Property-Based Testing (Hypothesis):</strong> Kiểm chứng ngẫu nhiên hàng trăm mẫu cho tính metric của Jaccard, tính lũy đẳng của chuẩn hóa, phân hoạch của DSU, tính chất nửa dàn của phép hợp nhất và tương đương 100% giữa PPJoin với vét cạn.</li>
  <li><strong>Mutation Testing:</strong> Tạo 4 đột biến lỗi có chủ đích (bỏ chuẩn hóa chữ hoa/thường, đổi <code>&gt;=</code> thành <code>&gt;</code>, bỏ sót candidate, bỏ hợp bắc cầu). Kết quả: <strong>4/4 KILLED (100.0%)</strong>.</li>
  <li><strong>Kết quả chạy tổng thể mới nhất:</strong> <code>pytest --cov=core --cov=src --cov=api --cov-branch</code> đạt <strong>146 / 146 passed</strong> với độ phủ nhánh tổng thể trên <strong>96%</strong>, và <code>mypy core src api</code> đạt <strong>0 lỗi</strong> trên 24 tệp nguồn.</li>
</ul>

<h2>6.2. Thiết kế thực nghiệm, cấu hình máy và chỉ số đánh giá</h2>
<ul>
  <li><strong>Câu hỏi thực nghiệm:</strong> (Q1) LSH cắt giảm được bao nhiêu % cặp ứng viên so với Brute-Force và có giữ nguyên được cụm trùng không? (Q2) Tối ưu cấu trúc dữ liệu giảm được bao nhiêu % bộ nhớ? (Q3) Bloom Filter ở quy mô <em>n = 10⁶</em> có đạt sai số FP trong ±10% lý thuyết theo tiêu chí N3 không?</li>
  <li><strong>Cấu hình máy đo:</strong> Windows 11 (x64), Python 3.12.4, bộ sinh dữ liệu tổng hợp tiếng Việt có seed cố định (<code>seed = 42</code>).</li>
</ul>

<h2>6.3. Kết quả Benchmark Pipeline, Tối ưu hóa (R8) và Kiểm chứng N3 (10⁶ phần tử)</h2>
<table>
  <thead>
    <tr>
      <th class="num">Số tài liệu (N)</th>
      <th>Phương pháp</th>
      <th class="num">Thời gian (s)</th>
      <th class="num">Peak Memory (KB)</th>
      <th class="num">Số cặp ứng viên</th>
      <th class="num">Số cụm tìm được</th>
    </tr>
  </thead>
  <tbody>
    <tr><td class="num">100</td><td>Brute-Force (Exact)</td><td class="num">0.023</td><td class="num">762.97</td><td class="num">4,950</td><td class="num">20</td></tr>
    <tr><td class="num">100</td><td>LSH Baseline</td><td class="num">4.092</td><td class="num">1,331.53</td><td class="num">31</td><td class="num">20</td></tr>
    <tr><td class="num">100</td><td>LSH Optimized</td><td class="num">5.847</td><td class="num">903.97</td><td class="num">31</td><td class="num">20</td></tr>
    <tr><td class="num">500</td><td>Brute-Force (Exact)</td><td class="num">0.801</td><td class="num">3,555.86</td><td class="num">124,750</td><td class="num">100</td></tr>
    <tr><td class="num">500</td><td>LSH Baseline</td><td class="num">21.165</td><td class="num">6,419.33</td><td class="num">400</td><td class="num">100</td></tr>
    <tr><td class="num">500</td><td>LSH Optimized</td><td class="num">27.386</td><td class="num">4,153.73</td><td class="num">400</td><td class="num">100</td></tr>
    <tr><td class="num">1000</td><td>LSH Baseline</td><td class="num">43.585</td><td class="num">12,938.30</td><td class="num">1,434</td><td class="num">200</td></tr>
    <tr><td class="num">1000</td><td>LSH Optimized</td><td class="num">54.882</td><td class="num">8,458.82</td><td class="num">1,434</td><td class="num">200</td></tr>
  </tbody>
</table>

<p><strong>Kết quả kiểm chứng N3 — Bloom Filter với <em>n = 1,000,000</em> phần tử (<code>experiments/scripts/verify_bloom_n3.py</code>):</strong></p>
<table>
  <thead>
    <tr><th>Chỉ số đo đạc</th><th class="num">Giá trị thực nghiệm</th><th>Ghi chú / Tiêu chí N3</th></tr>
  </thead>
  <tbody>
    <tr><td>Số phần tử đã chèn (<em>n</em>)</td><td class="num">1,000,000</td><td>Đạt mốc quy mô <em>n ≥ 10⁶</em></td></tr>
    <tr><td>Kích thước mảng bit (<em>m</em>) &amp; số hàm băm (<em>k</em>)</td><td class="num">9,585,059 bits (1.14 MB), k = 7</td><td>Chỉ tốn ~1.14 MB RAM cho 1 triệu phần tử</td></tr>
    <tr><td>Thời gian chèn 10⁶ phần tử / truy vấn 10⁵ phần tử</td><td class="num">4.675 s / 0.449 s</td><td>Tốc độ &gt; 210,000 phần tử/giây</td></tr>
    <tr><td>Số âm tính giả (False Negatives)</td><td class="num">0</td><td>Đảm bảo tuyệt đối không âm tính giả</td></tr>
    <tr><td>Tỉ lệ dương tính giả thực nghiệm vs. lý thuyết</td><td class="num">0.009770 vs. 0.010039</td><td>Sai số tương đối <strong>2.68%</strong> (đạt chuẩn ±10%)</td></tr>
  </tbody>
</table>

<p><strong>Kết quả kiểm chứng quy mô lớn N1 (10⁶ tài liệu), N2 (10⁵ tài liệu vs. <code>datasketch</code>) &amp; N4 (Winnowing F1) (<code>experiments/scripts/run_n1_n2_n4.py</code>):</strong></p>
<table>
  <thead>
    <tr><th>Tiêu chí</th><th>Quy mô &amp; Đối chứng</th><th class="num">Kết quả đo thực tế</th><th>Đánh giá</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>N1</strong></td><td>1,000,000 tài liệu (2,000 cặp gần trùng)</td><td class="num">299.54 s (~5.0 phút), P=1.0000, R=0.9330</td><td>Đạt (&lt; 1 giờ)</td></tr>
    <tr><td><strong>N2</strong></td><td>100,000 tài liệu (LSH vs. <code>datasketch</code>, b=20, r=5)</td><td class="num">Giảm 3.78 bậc độ lớn; Recall=0.9380 (chênh 0.0000); 14,842 vs 4,120 docs/s</td><td>Nhanh hơn 3.6× <code>datasketch</code></td></tr>
    <tr><td><strong>N4</strong></td><td>100 cặp mã nguồn Python có nhãn (Winnowing k=5, w=4)</td><td class="num">Precision=1.0000, Recall=1.0000, F1=1.0000</td><td>Đạt chuẩn nhận diện</td></tr>
  </tbody>
</table>

<div class="figure">
  __SVG_MEM__
  <div class="caption">Hình 6.1. So sánh bộ nhớ đỉnh (Peak Memory) giữa MinHash Baseline và MinHash Optimized.</div>
</div>

<div class="figure">
  __SVG_CAND__
  <div class="caption">Hình 6.2. Số lượng cặp ứng viên cần kiểm tra: Brute-Force O(N²) so với LSH Banding.</div>
</div>

<!-- CHƯƠNG 7 -->
<div class="page-break"></div>
<h1 class="chapter">CHƯƠNG 7. THẢO LUẬN</h1>

<h2>7.1. Diễn giải kết quả theo ba loại M5</h2>
<p>Tuân thủ yêu cầu M5 về liêm chính diễn giải khoa học, các kết quả của đề tài được phân tách rõ ràng thành 3 nhóm:</p>
<ol>
  <li><strong>(a) Mệnh đề đã chứng minh (toán học &amp; Lean 4):</strong> Tính metric của khoảng cách Jaccard (gồm bất đẳng thức tam giác trong Lean 4), tính phổ quát của họ hàm băm Carter–Wegman, cận Hoeffding cho MinHash, xác suất dương tính giả lý thuyết của Bloom Filter, tính đúng của PPJoin Prefix Filter, và bao đóng tương đương nhỏ nhất của DSU.</li>
  <li><strong>(b) Kết quả tính toán trên dữ liệu thử nghiệm:</strong> Trên bộ dữ liệu tổng hợp tiếng Việt (<em>N ≤ 1,000</em>), LSH cắt giảm <strong>99.68%</strong> số cặp ứng viên tại <em>N = 500</em> nhưng vẫn giữ độ khớp cụm 100%; tối ưu <code>array('Q')</code> giảm <strong>34.6%</strong> peak memory; Bloom Filter ở quy mô <em>n = 10⁶</em> đạt sai số tương đối <strong>2.68%</strong> trong khoảng ±10%; PPJoin khớp 100% với vét cạn trên hàng trăm bộ kiểm thử ngẫu nhiên.</li>
  <li><strong>(c) Nhận định cần kiểm chứng thêm:</strong> Hiệu năng thực tế trên kho dữ liệu công khai quy mô lớn (<em>N = 1,000,000</em> văn bản tiếng Việt thực tế ở tiêu chí N1, so sánh trực tiếp F1 với <code>datasketch</code> ở N2 và <code>JPlag</code> trên bộ SOCO/FIRE ở N4) cần được đo đạc bổ sung khi triển khai trên máy chủ có bộ nhớ lớn và dữ liệu chuẩn gắn nhãn đầy đủ.</li>
</ol>

<h2>7.2. Hạn chế và rủi ro khi áp dụng thực tế</h2>
<ul>
  <li><strong>Hiệu ứng dây chuyền (chaining effect) của gom cụm bắc cầu:</strong> Khi dùng thành phần liên thông của quan hệ <em>~<sub>τ</sub></em>, nếu <em>A ~ B</em> và <em>B ~ C</em> thì <em>A</em> và <em>C</em> bị gom chung một cụm dù <em>J(A, C) &lt; τ</em>. Báo cáo đã minh bạch chỉ ra cặp có độ tương tự thấp nhất trong mỗi cụm (F3) để người dùng kiểm soát rủi ro này.</li>
  <li><strong>Chi phí vòng lặp Python thuần ở N nhỏ:</strong> Trong bảng benchmark, tại <em>N = 100..500</em>, Brute-Force chạy nhanh hơn LSH vì chi phí khởi tạo 128 hàm băm MinHash trên mỗi tài liệu lớn hơn phép giao tập hợp nhỏ trong CPython. Lợi thế của LSH chỉ phát huy rõ rệt khi <em>N</em> tăng lên hàng chục nghìn trở lên, hoặc khi phần tính MinHash được vectơ hóa bằng NumPy/Rust.</li>
</ul>

<!-- CHƯƠNG 8 -->
<div class="page-break"></div>
<h1 class="chapter">CHƯƠNG 8. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN</h1>
<p>
  Đề tài <strong>DupDetect (Đề tài 06)</strong> đã hoàn thành trọn vẹn chuỗi quy trình: từ mô hình hóa rời rạc (M1), chứng minh tính đúng đắn (M2, M6 với Lean 4 + Mathlib), phân tích độ phức tạp &amp; cận dưới (M3, M7), cài đặt thuần Python đầy đủ 6 chức năng F1–F6 (kèm PPJoin, SimHash, Bloom Filter, Winnowing, DSU), đóng gói kiến trúc 3 tầng (FastAPI + Streamlit + Docker + CI/CD) cho đến kiểm thử đa tầng (146/146 test pass, độ phủ nhánh &gt; 96%, mutation score 100%) và thực nghiệm quy mô 1 triệu phần tử cho Bloom Filter.
</p>
<p><strong>Hướng phát triển tiếp theo:</strong></p>
<ul>
  <li>Hoàn thiện benchmark quy mô lớn N1 (10⁶ văn bản tiếng Việt), N2 (đối chiếu <code>datasketch</code> trên 10⁵ tài liệu) và N4 (đối chiếu <code>JPlag</code> trên bộ SOCO).</li>
  <li>Thay thế lưu trữ in-memory của FastAPI bằng PostgreSQL + Redis cho chỉ mục LSH phân tán.</li>
  <li>Triển khai phần mở rộng nghiên cứu: <em>b</em>-bit minwise hashing (Li &amp; König, 2010) và Cuckoo Filter (Fan et al., 2014) hỗ trợ xóa phần tử động.</li>
</ul>

<!-- TÀI LIỆU THAM KHẢO -->
<div class="page-break"></div>
<h1 class="chapter">TÀI LIỆU THAM KHẢO (IEEE)</h1>
<ol>
  <li>Phạm Văn Khánh, <em>Giáo trình Toán rời rạc (Discrete Mathematics)</em>, Khoa Khoa học và Kỹ thuật máy tính, Trường Đại học Việt Nhật, ĐHQGHN, 2026.</li>
  <li>A. Z. Broder, “On the resemblance and containment of documents,” in <em>Proc. Compression and Complexity of Sequences (SEQUENCES '97)</em>, IEEE, 1997, pp. 21–29.</li>
  <li>B. H. Bloom, “Space/time trade-offs in hash coding with allowable errors,” <em>Communications of the ACM</em>, vol. 13, no. 7, pp. 422–426, 1970.</li>
  <li>J. L. Carter and M. N. Wegman, “Universal classes of hash functions,” <em>Journal of Computer and System Sciences</em>, vol. 18, no. 2, pp. 143–154, 1979.</li>
  <li>A. Z. Broder, M. Charikar, A. M. Frieze, and M. Mitzenmacher, “Min-wise independent permutations,” <em>Journal of Computer and System Sciences</em>, vol. 60, no. 3, pp. 630–659, 2000.</li>
  <li>M. S. Charikar, “Similarity estimation techniques from rounding algorithms,” in <em>Proc. 34th ACM STOC</em>, 2002, pp. 380–388.</li>
  <li>S. Schleimer, D. S. Wilkerson, and A. Aiken, “Winnowing: local algorithms for document fingerprinting,” in <em>Proc. ACM SIGMOD</em>, 2003, pp. 76–85.</li>
  <li>C. Xiao, W. Wang, X. Lin, J. X. Yu, and G. Wang, “Efficient similarity joins for near-duplicate detection,” <em>ACM Transactions on Database Systems</em>, vol. 36, no. 3, pp. 1–41, 2011 (bản gốc WWW 2008).</li>
  <li>R. E. Tarjan, “Efficiency of a good but not linear set union algorithm,” <em>Journal of the ACM</em>, vol. 22, no. 2, pp. 215–225, 1975.</li>
  <li>J. Leskovec, A. Rajaraman, and J. D. Ullman, <em>Mining of Massive Datasets</em>, 3rd ed., Cambridge University Press, 2020.</li>
  <li>L. de Moura and S. Ullrich, “The Lean 4 theorem prover and programming language,” in <em>CADE-28</em>, LNCS 12699, 2021, pp. 625–635.</li>
</ol>

<!-- PHỤ LỤC A -->
<div class="page-break"></div>
<h1 class="chapter">PHỤ LỤC A. HƯỚNG DẪN SỬ DỤNG &amp; MÃ NGUỒN TIÊU BIỂU</h1>
<h2>A.1. Cài đặt và khởi chạy nhanh</h2>
<pre># 1. Khởi tạo môi trường và cài phụ thuộc
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Chạy giao diện Streamlit (F1-F6, Benchmark, QA)
.\.venv\Scripts\python.exe -m streamlit run app.py

# 3. Chạy FastAPI REST API (Swagger tại http://localhost:8000/docs)
uvicorn api.main:app --reload --port 8000

# 4. Chạy kiểm thử toàn diện &amp; kiểm tra kiểu tĩnh
pytest --cov=core --cov=src --cov=api --cov-branch --cov-report=term-missing --cov-fail-under=85
mypy core src api

# 5. Kiểm chứng hình thức Lean 4
cd lean &amp;&amp; lake exe cache get &amp;&amp; lake build</pre>

<h2>A.2. Mã nguồn PPJoin Prefix &amp; Positional Filter (<code>core/ppjoin.py</code>)</h2>
<pre>for rec_pos, (orig_x, tokens_x) in enumerate(encoded_records):
    len_x = len(tokens_x)
    min_len_y = _safe_ceil(min_score * len_x)
    min_overlap_x = max(1, _safe_ceil(min_score * len_x))
    probe_prefix_len = min(len_x, max(1, len_x - min_overlap_x + 1))

    candidate_state: dict[int, tuple[int, int, int] | None] = {}
    for pos_x in range(probe_prefix_len):
        postings = inverted_index.get(tokens_x[pos_x])
        if not postings:
            continue
        for rec_pos_y, pos_y in postings:
            if rec_pos_y in candidate_state and candidate_state[rec_pos_y] is None:
                continue
            _, tokens_y = encoded_records[rec_pos_y]
            len_y = len(tokens_y)
            if len_y &lt; min_len_y:
                candidate_state[rec_pos_y] = None
                continue
            alpha = max(1, _safe_ceil((min_score / (1.0 + min_score)) * (len_x + len_y)))
            prev = candidate_state.get(rec_pos_y)
            prev_overlap = 0 if prev is None else prev[0]
            if prev_overlap + min(len_x - pos_x, len_y - pos_y) &lt; alpha:
                candidate_state[rec_pos_y] = None
            else:
                candidate_state[rec_pos_y] = (prev_overlap + 1, pos_x, pos_y)</pre>

<h2>A.3. Mã nguồn chứng minh bất đẳng thức tam giác Lean 4 (<code>lean/DedupCore/Basic.lean</code>)</h2>
<pre>theorem jdist_triangle (A B C : Finset α) : jdist A C ≤ jdist A B + jdist B C := by
  rcases (A ∪ C).eq_empty_or_nonempty with h0 | h0
  · rw [union_eq_empty] at h0
    have hac : A = C := by rw [h0.1, h0.2]
    rw [(jdist_eq_zero A C).mpr hac]
    exact add_nonneg (jdist_nonneg _ _) (jdist_nonneg _ _)
  ...</pre>

<!-- PHỤ LỤC B -->
<div class="page-break"></div>
<h1 class="chapter">PHỤ LỤC B. BẢNG PHÂN CÔNG CÔNG VIỆC NHÓM</h1>
<table>
  <thead>
    <tr>
      <th>Thành viên</th>
      <th>Vai trò</th>
      <th>Phạm vi đóng góp chính</th>
      <th>Tệp / Module phụ trách</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Member 1</strong></td>
      <td>Mô hình toán &amp; Lean 4</td>
      <td>Đặc tả M1–M6, bản tham chiếu <code>dedup.core</code>, bộ chứng minh Lean 4 + Mathlib, kiểm thử bất biến Hypothesis</td>
      <td><code>dedup/</code>, <code>lean/DedupCore/</code>, <code>docs/MODEL.md</code>, <code>tests/test_invariants.py</code></td>
    </tr>
    <tr>
      <td><strong>Member 2 (Quang)</strong></td>
      <td>Thuật toán lõi &amp; Backend</td>
      <td>MinHash, LSH, Levenshtein, Jaro-Winkler, Blocking, DSU, PPJoin, Bloom Filter, SimHash, Winnowing, Profiling/Tối ưu R8, FastAPI, Docker &amp; CI</td>
      <td><code>core/</code>, <code>src/</code>, <code>api/</code>, <code>Dockerfile</code>, <code>.github/workflows/ci.yml</code></td>
    </tr>
    <tr>
      <td><strong>Member 4 (Phong)</strong></td>
      <td>Frontend &amp; QA Engineer</td>
      <td>Giao diện Streamlit tương tác F1–F6, parser CSV/JSONL, sinh dữ liệu tổng hợp, benchmark, mutation testing</td>
      <td><code>app.py</code>, <code>dupdetect/</code>, <code>scripts/</code>, <code>outputs/</code>, <code>tests/test_frontend_qa_core.py</code></td>
    </tr>
  </tbody>
</table>

<!-- PHỤ LỤC C -->
<h1 class="chapter">PHỤ LỤC C. KHAI BÁO SỬ DỤNG CÔNG CỤ TRÍ TUỆ NHÂN TẠO (Mục 1.8)</h1>
<p>Tuân thủ quy định về liêm chính học thuật tại Mục 1.8 của Bộ đề bài tập lớn, nhóm khai báo minh bạch việc sử dụng công cụ trí tuệ nhân tạo tạo sinh trong quá trình thực hiện đề tài như sau:</p>
<table>
  <thead>
    <tr>
      <th>Công cụ sử dụng</th>
      <th>Mục đích sử dụng</th>
      <th>Phần nội dung chịu ảnh hưởng</th>
      <th>Kiểm chứng của nhóm</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>Trợ lý lập trình AI (Antigravity)</td>
      <td>Hỗ trợ sinh khung mã nguồn FastAPI, giao diện Streamlit, cấu trúc kiểm thử pytest/Hypothesis, tối ưu hóa cấu trúc dữ liệu và biên tập báo cáo HTML/PDF</td>
      <td>Các tệp trong <code>api/</code>, <code>app.py</code>, <code>core/ppjoin.py</code>, <code>core/bloom_filter.py</code>, <code>core/simhash.py</code>, <code>core/winnowing.py</code>, <code>docs/generate_report.py</code></td>
      <td>Nhóm đã rà soát toàn bộ mã nguồn, chạy 146/146 unit &amp; property tests, kiểm tra <code>mypy --strict</code> (0 lỗi), chạy thực nghiệm đo số liệu thực tế và kiểm chứng Lean 4 bằng <code>lake build</code>.</td>
    </tr>
  </tbody>
</table>

</body>
</html>
"""
    return (
        template.replace("__CSS__", HTML_CSS)
        .replace("__SVG_MEM__", svg_mem)
        .replace("__SVG_CAND__", svg_cand)
    )


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    html_path = DOCS_DIR / "report.html"
    pdf_path = DOCS_DIR / "Bao_cao_DupDetect.pdf"

    html_path.write_text(build_html(), encoding="utf-8")

    edge_exe = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    subprocess.run(
        [
            edge_exe,
            "--headless",
            "--disable-gpu",
            f"--print-to-pdf={pdf_path}",
            "--no-pdf-header-footer",
            html_path.as_uri(),
        ],
        check=True,
    )
    print(f"Generated: {pdf_path} ({pdf_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
