from __future__ import annotations

import html
import math
from pathlib import Path
import re
import sys
import time

import pandas as pd
import requests
import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.bloom_filter import BloomFilter
from core.simhash import hamming_distance, simhash_cosine_estimate, simhash_signature
from core.text_utils import jaccard_similarity as core_jaccard, normalize_vietnamese, shingle_text
from core.winnowing import compare_code_sources
from dupdetect.benchmark import run_benchmark
from dupdetect.core import build_duplicate_groups, detect_duplicates
from dupdetect.io_utils import infer_fields, load_records, map_rows_to_records
from dupdetect.mutation_testing import run_mutation_tests
from src.algorithms.lsh import candidate_probability, lsh
from src.algorithms.minhash import estimate_jaccard, minhash


def _highlight_text_html(text: str, shared_tokens: set[str]) -> str:
    """Highlight matching normalized word tokens safely as inline HTML."""
    parts = re.split(r"(\s+)", text)
    rendered: list[str] = []
    for part in parts:
        if not part or part.isspace():
            rendered.append(html.escape(part))
            continue
        cleaned = normalize_vietnamese(part)
        escaped = html.escape(part)
        if cleaned and cleaned in shared_tokens:
            rendered.append(
                f'<mark style="background:#fde68a;color:#0f172a;padding:1px 3px;border-radius:3px;">{escaped}</mark>'
            )
        else:
            rendered.append(escaped)
    return "".join(rendered)


def _highlight_code_tokens_html(tokens: list[str], matched_indices: set[int]) -> str:
    """Render normalized code tokens with matched Winnowing spans highlighted."""
    rendered: list[str] = []
    for idx, tok in enumerate(tokens):
        escaped = html.escape(tok)
        if idx in matched_indices:
            rendered.append(
                f'<mark style="background:#bbf7d0;color:#064e3b;padding:1px 3px;border-radius:3px;font-family:monospace;">{escaped}</mark>'
            )
        else:
            rendered.append(f'<span style="font-family:monospace;">{escaped}</span>')
    return " ".join(rendered)


def _render_kpi_cards(metrics: list[tuple[str, str, str]]) -> str:
    cards = []
    for label, value, sub in metrics:
        cards.append(
            f"""<div style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;padding:14px 16px;color:#f8fafc;">
              <div style="font-size:11.5px;color:#94a3b8;text-transform:uppercase;letter-spacing:0.5px;">{html.escape(label)}</div>
              <div style="font-size:24px;font-weight:700;margin:4px 0;color:#38bdf8;">{html.escape(value)}</div>
              <div style="font-size:11.5px;color:#cbd5e1;">{html.escape(sub)}</div>
            </div>"""
        )
    return (
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:8px 0 16px 0;">'
        + "".join(cards)
        + "</div>"
    )


def _render_cluster_network_svg(
    num_docs: int,
    pairs: list[object],
    groups: list[list[int]],
) -> str:
    """Render an interactive-style dark cluster network SVG similar to graph analytics."""
    if num_docs == 0:
        return ""
    width, height = 760, 320
    palette = ["#f43f5e", "#34d399", "#38bdf8", "#f59e0b", "#a78bfa", "#fb7185"]
    node_group: dict[int, int] = {}
    for g_idx, grp in enumerate(groups):
        for doc_idx in grp:
            node_group[doc_idx] = g_idx

    coords: dict[int, tuple[float, float]] = {}
    cx, cy = width / 2.0, height / 2.0
    radius_outer = min(width, height) * 0.36
    max_nodes = min(num_docs, 48)
    for i in range(max_nodes):
        angle = (2 * math.pi * i) / max_nodes
        g_idx = node_group.get(i, -1)
        r = radius_outer * (0.58 if g_idx >= 0 else 0.92)
        coords[i] = (cx + r * math.cos(angle), cy + r * math.sin(angle))

    lines = []
    for p in pairs:
        li = getattr(p, "left_index", -1)
        ri = getattr(p, "right_index", -1)
        if li in coords and ri in coords:
            x1, y1 = coords[li]
            x2, y2 = coords[ri]
            color = palette[node_group.get(li, 0) % len(palette)]
            lines.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="{color}" stroke-opacity="0.65" stroke-width="1.8" />'
            )

    circles = []
    for i, (x, y) in coords.items():
        g_idx = node_group.get(i, -1)
        color = palette[g_idx % len(palette)] if g_idx >= 0 else "#64748b"
        rad = 7 if g_idx >= 0 else 4.5
        circles.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad}" fill="{color}" stroke="#0f172a" stroke-width="1.5">'
            f"<title>Doc #{i}</title></circle>"
        )

    return (
        f'<svg viewBox="0 0 {width} {height}" width="100%" style="background:#0b1220;border-radius:10px;border:1px solid #1e293b;">'
        + "".join(lines)
        + "".join(circles)
        + "</svg>"
    )


def _render_bloom_bit_array(bf: BloomFilter, query_item: str, max_cells: int = 24) -> str:
    """Render a visual Bit Array grid highlighting positions hit by query_item."""
    positions = set(bf._positions(query_item))
    display_positions = [pos % max_cells for pos in positions]
    cells = []
    for idx in range(max_cells):
        hit = idx in display_positions
        bg = "#2563eb" if hit else "#334155"
        bit_val = "1" if hit else "0"
        cells.append(
            f'<div style="width:28px;height:32px;background:{bg};color:#fff;border-radius:4px;'
            f'display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:10px;">'
            f'<span>{bit_val}</span><span style="font-size:8px;opacity:0.75;">{idx}</span></div>'
        )
    return (
        '<div style="background:#0f172a;padding:12px;border-radius:8px;border:1px solid #1e293b;margin:8px 0;">'
        '<div style="color:#94a3b8;font-size:11px;margin-bottom:6px;">Minh họa Bit Array (các bit màu xanh dương được kích hoạt bởi phần tử truy vấn)</div>'
        '<div style="display:flex;flex-wrap:wrap;gap:4px;">'
        + "".join(cells)
        + "</div></div>"
    )


def _render_code_diff_panel(title: str, source: str, matched_tokens: set[str]) -> str:
    """Render source code with line numbers and soft red/pink highlight on matched lines."""
    lines_html = []
    for lineno, line in enumerate(source.splitlines(), start=1):
        escaped = html.escape(line) if line else "&nbsp;"
        is_match = any(tok in line for tok in matched_tokens if len(tok) >= 2)
        bg = "#ffe4e6" if is_match else "#ffffff"
        lines_html.append(
            f'<div style="display:flex;background:{bg};font-family:Consolas,monospace;font-size:12px;line-height:1.5;">'
            f'<span style="width:36px;text-align:right;padding-right:10px;color:#94a3b8;user-select:none;border-right:1px solid #e2e8f0;">{lineno}</span>'
            f'<span style="padding-left:10px;white-space:pre-wrap;color:#0f172a;">{escaped}</span></div>'
        )
    return (
        f'<div style="border:1px solid #cbd5e1;border-radius:8px;overflow:hidden;background:#ffffff;">'
        f'<div style="background:#f8fafc;padding:8px 12px;border-bottom:1px solid #cbd5e1;font-weight:600;font-size:12.5px;color:#334155;">{html.escape(title)}</div>'
        f'<div style="max-height:320px;overflow-y:auto;">{"".join(lines_html)}</div></div>'
    )


st.set_page_config(page_title="DupDetect", page_icon="🔎", layout="wide")
st.title("🔎 DupDetect")
st.caption("Phát hiện tài liệu trùng lặp · Gom nhóm bản ghi · Thực nghiệm & QA")


def _read_demo_rows() -> list[dict[str, object]]:
    demo_path = ROOT / "sample_data" / "demo_documents.csv"
    return load_records(demo_path.name, demo_path.read_bytes())


def _field_index(options: list[str], guessed: str | None) -> int:
    return options.index(guessed) if guessed in options else 0


if "uploaded_corpus" not in st.session_state:
    st.session_state["uploaded_corpus"] = {}  # filename -> bytes
if "uploader_key" not in st.session_state:
    st.session_state["uploader_key"] = 0

with st.sidebar:
    st.header("1. Dữ liệu đầu vào")
    picked_files = st.file_uploader(
        "Thêm file vào kho (chọn từng file hoặc nhiều file)",
        type=["csv", "json", "jsonl", "ndjson", "txt"],
        accept_multiple_files=True,
        key=f"uploader_{st.session_state['uploader_key']}",
    )
    if picked_files:
        for f in picked_files:
            st.session_state["uploaded_corpus"][f.name] = f.getvalue()
        st.session_state["uploader_key"] += 1
        st.rerun()

    corpus_files: dict[str, bytes] = st.session_state["uploaded_corpus"]
    if corpus_files:
        for fname in list(corpus_files.keys()):
            fsize = len(corpus_files[fname])
            size_str = f"{fsize / 1024:.1f}KB" if fsize >= 1024 else f"{fsize}B"
            c_info, c_del = st.columns([0.82, 0.18])
            with c_info:
                st.markdown(
                    f'<div style="font-size:13px;line-height:1.25;padding:4px 0;">'
                    f'📄 <strong>{html.escape(fname)}</strong><br/>'
                    f'<span style="font-size:11px;color:#94a3b8;">{size_str}</span></div>',
                    unsafe_allow_html=True,
                )
            with c_del:
                if st.button("✕", key=f"del_{fname}", help=f"Xóa {fname}"):
                    del st.session_state["uploaded_corpus"][fname]
                    st.rerun()
        if st.button("Xóa tất cả", use_container_width=True):
            st.session_state["uploaded_corpus"] = {}
            st.session_state["uploader_key"] += 1
            st.rerun()

    use_demo = st.checkbox("Dùng dữ liệu minh họa", value=not corpus_files)
    threshold = st.slider("Ngưỡng Jaccard", min_value=0.30, max_value=1.00, value=0.75, step=0.05)
    method_label = st.radio(
        "Phương pháp phát hiện",
        ["Tối ưu (Inverted Index)", "Đối chứng (Brute-force)"],
        help="Brute-force so sánh mọi cặp; Inverted Index chỉ xác minh các cặp có ít nhất một token chung.",
    )
    use_rest_api = st.checkbox(
        "Kết nối qua FastAPI REST API",
        value=False,
        help="Bật để gọi trực tiếp các endpoint /api/v1/... trên FastAPI backend (mặc định http://127.0.0.1:8000).",
    )
    api_base_url = (
        st.text_input("Địa chỉ FastAPI", value="http://127.0.0.1:8000").rstrip("/")
        if use_rest_api
        else "http://127.0.0.1:8000"
    )

rows: list[dict[str, object]] = []
source_name = "Chưa có dữ liệu"
load_error: str | None = None
try:
    if corpus_files:
        for fname, raw_bytes in corpus_files.items():
            if fname.lower().endswith(".txt"):
                text_val = raw_bytes.decode("utf-8-sig", errors="replace").strip()
                if text_val:
                    rows.append({"id": fname, "title": fname, "content": text_val})
            else:
                rows.extend(load_records(fname, raw_bytes))
        source_name = ", ".join(corpus_files.keys())
    elif use_demo:
        rows = _read_demo_rows()
        source_name = "sample_data/demo_documents.csv"
except Exception as exc:  # Surface parser errors in the UI.
    load_error = str(exc)

if load_error:
    st.error(f"Không thể đọc dữ liệu: {load_error}")

if rows:
    columns = list(dict.fromkeys(str(key) for row in rows for key in row.keys()))
    guesses = infer_fields(rows)
    with st.sidebar:
        st.header("2. Ánh xạ cột")
        content_field = st.selectbox(
            "Cột nội dung *", columns, index=_field_index(columns, guesses["content"])
        )
        id_options = ["(Tự tạo ID)"] + columns
        id_guess = guesses["id"]
        id_choice = st.selectbox(
            "Cột ID", id_options, index=_field_index(id_options, id_guess) if id_guess else 0
        )
        title_options = ["(Không dùng tiêu đề)"] + columns
        title_guess = guesses["title"]
        title_choice = st.selectbox(
            "Cột tiêu đề",
            title_options,
            index=_field_index(title_options, title_guess) if title_guess else 0,
        )
        id_field = None if id_choice == "(Tự tạo ID)" else id_choice
        title_field = None if title_choice == "(Không dùng tiêu đề)" else title_choice
        try:
            standard_records = map_rows_to_records(rows, content_field, id_field, title_field)
        except Exception as exc:
            standard_records = []
            st.error(str(exc))
        run_clicked = st.button("Phân tích trùng lặp", type="primary", use_container_width=True)
else:
    standard_records = []
    run_clicked = False

if run_clicked and standard_records:
    selected_method = "optimized" if method_label.startswith("Tối ưu") else "brute_force"
    with st.spinner("Đang phân tích các bản ghi..."):
        t_start = time.perf_counter()
        prepared, pairs = detect_duplicates(
            standard_records, threshold=threshold, method=selected_method
        )
        groups = build_duplicate_groups(pairs, len(prepared))
        elapsed_ms = (time.perf_counter() - t_start) * 1000.0

        # Compute LSH Candidate Pairs separately from Verified Duplicates.
        sigs: list[list[int]] = []
        bf = BloomFilter.from_capacity(expected_items=max(100, len(prepared) * 2), false_positive_rate=0.01)
        for rec in prepared:
            shingles = shingle_text(rec.content, k=3)
            sigs.append(minhash(shingles, num_hashes=128, seed=42))
            bf.add(normalize_vietnamese(rec.content))
        lsh_candidates = lsh(sigs, bands=16)
        candidate_count = (
            len(lsh_candidates)
            if selected_method == "optimized"
            else (len(prepared) * (len(prepared) - 1)) // 2
        )
        avg_sim = (sum(p.similarity for p in pairs) / len(pairs)) if pairs else 0.0

    st.session_state["analysis"] = {
        "records": prepared,
        "pairs": pairs,
        "groups": groups,
        "threshold": threshold,
        "method": method_label,
        "source": source_name,
        "candidate_pairs": candidate_count,
        "verified_duplicates": len(pairs),
        "avg_similarity": avg_sim,
        "bloom_fp_rate": bf.theoretical_fp_rate(),
        "processing_ms": elapsed_ms,
    }

analysis = st.session_state.get("analysis")

analysis_tab, query_tab, bloom_tab, code_tab, experiment_tab, qa_tab, guide_tab = st.tabs(
    [
        "F1/F3/F6 · Phát hiện & Cụm",
        "F2 · Truy vấn tương tự",
        "F4 · Bloom Filter",
        "F5/F6 · So sánh code",
        "Thực nghiệm R5/R8",
        "Kiểm thử QA",
        "Giới thiệu & cách dùng",
    ]
)

with analysis_tab:
    st.subheader("Dashboard & Kết quả phát hiện trùng lặp")
    if analysis:
        records = analysis["records"]
        pairs = analysis["pairs"]
        groups = analysis["groups"]
        candidate_pairs_cnt = analysis.get("candidate_pairs", len(pairs))
        verified_dups_cnt = analysis.get("verified_duplicates", len(pairs))
        avg_sim = analysis.get("avg_similarity", 0.0)
        bloom_fp = analysis.get("bloom_fp_rate", 0.0)
        proc_ms = analysis.get("processing_ms", 0.0)

        kpi_html = _render_kpi_cards(
            [
                ("Indexed Documents", f"{len(records):,}", "Tổng số tài liệu đã lập chỉ mục"),
                ("Candidate Pairs", f"{candidate_pairs_cnt:,}", "Số cặp ứng viên LSH tìm thấy"),
                ("Verified Duplicates", f"{verified_dups_cnt:,}", "Số cặp vượt ngưỡng sau xác minh"),
                ("Duplicate Clusters", f"{len(groups):,}", "Số cụm tài liệu liên thông"),
                ("Average Similarity", f"{avg_sim * 100:.1f}%", "Độ tương đồng trung bình"),
                ("Bloom FP Rate", f"{bloom_fp * 100:.4f}%", "Tỉ lệ dương tính giả lý thuyết"),
                ("Processing Time", f"{proc_ms:.1f} ms", "Thời gian xử lý pipeline"),
            ]
        )
        st.markdown(kpi_html, unsafe_allow_html=True)
        st.caption(
            f"Nguồn: {analysis['source']} · Phương pháp: {analysis['method']} · "
            f"Ngưỡng Jaccard: {analysis['threshold']:.2f} · "
            f"Lưu ý: Candidate Pairs ({candidate_pairs_cnt}) ≠ Verified Duplicates ({verified_dups_cnt})"
        )

        # Cluster Network & LSH S-Curve row.
        viz_col1, viz_col2 = st.columns([1.3, 1.0])
        with viz_col1:
            st.markdown("#### Đồ thị cụm tài liệu (Cluster Network)")
            st.markdown(_render_cluster_network_svg(len(records), pairs, groups), unsafe_allow_html=True)
        with viz_col2:
            st.markdown("#### Đường cong LSH S-Curve (b=16, r=8)")
            scurve_df = pd.DataFrame(
                {
                    "Jaccard (s)": [i / 20 for i in range(21)],
                    "Xác suất ứng viên P(s)": [candidate_probability(i / 20, 16, 8) for i in range(21)],
                }
            ).set_index("Jaccard (s)")
            st.line_chart(scurve_df, height=250)

        if pairs:
            st.markdown("#### Các cặp tài liệu trùng")
            pair_rows = []
            for pair in pairs:
                badge = "🔴 Cao" if pair.similarity >= 0.85 else ("🟠 Trung bình" if pair.similarity >= 0.65 else "🟢 Thấp")
                pair_rows.append(
                    {
                        "ID tài liệu A": pair.left_id,
                        "ID tài liệu B": pair.right_id,
                        "Mức độ": badge,
                        "Similarity Score": f"{pair.similarity * 100:.1f}%",
                        "Token chung": len(pair.common_tokens),
                        "Giải thích": pair.explanation,
                    }
                )
            st.dataframe(pd.DataFrame(pair_rows), use_container_width=True, hide_index=True)

            labels = [
                f"{pair.left_id} ↔ {pair.right_id} ({pair.similarity:.3f})"
                for pair in pairs
            ]
            selected_pair_index = st.selectbox(
                "Xem giải thích chi tiết", range(len(labels)), format_func=lambda index: labels[index]
            )
            selected_pair = pairs[selected_pair_index]
            left_record = records[selected_pair.left_index]
            right_record = records[selected_pair.right_index]
            left_col, right_col = st.columns(2)
            shared_set = set(selected_pair.common_tokens)
            with left_col:
                st.markdown(f"**{left_record.record_id} · {left_record.title or 'Không có tiêu đề'}**")
                st.markdown(
                    f'<div style="border:1px solid #cbd5e1;border-radius:6px;padding:10px;line-height:1.6;">{_highlight_text_html(left_record.content, shared_set)}</div>',
                    unsafe_allow_html=True,
                )
            with right_col:
                st.markdown(f"**{right_record.record_id} · {right_record.title or 'Không có tiêu đề'}**")
                st.markdown(
                    f'<div style="border:1px solid #cbd5e1;border-radius:6px;padding:10px;line-height:1.6;">{_highlight_text_html(right_record.content, shared_set)}</div>',
                    unsafe_allow_html=True,
                )
            st.info(selected_pair.explanation)

            st.markdown("#### Nhóm bản ghi trùng (thành phần liên thông · F3)")
            cluster_summary_rows = []
            group_rows = []
            for group_number, group in enumerate(groups, start=1):
                group_name = f"G{group_number:03d}"
                rep_record = records[group[0]]
                min_sim = 1.0
                min_pair_label = "—"
                if len(group) > 1:
                    for a_i in range(len(group)):
                        for b_i in range(a_i + 1, len(group)):
                            idx_a, idx_b = group[a_i], group[b_i]
                            sim = core_jaccard(
                                shingle_text(records[idx_a].content, k=3),
                                shingle_text(records[idx_b].content, k=3),
                            )
                            if min_pair_label == "—" or sim < min_sim:
                                min_sim = sim
                                min_pair_label = f"{records[idx_a].record_id} ↔ {records[idx_b].record_id}"
                cluster_summary_rows.append(
                    {
                        "Nhóm": group_name,
                        "Số bản ghi": len(group),
                        "Bản ghi đại diện (đề xuất)": f"{rep_record.record_id} ({rep_record.title or 'Không tiêu đề'})",
                        "Cặp tương tự thấp nhất": min_pair_label,
                        "Độ tương tự thấp nhất": round(min_sim, 4),
                    }
                )
                for index in group:
                    record = records[index]
                    group_rows.append(
                        {
                            "Nhóm": group_name,
                            "ID": record.record_id,
                            "Đại diện": "✓" if index == group[0] else "",
                            "Tiêu đề": record.title,
                            "Nội dung": record.content,
                        }
                    )
            st.dataframe(pd.DataFrame(cluster_summary_rows), use_container_width=True, hide_index=True)
            grouped_df = pd.DataFrame(group_rows)
            st.dataframe(grouped_df, use_container_width=True, hide_index=True)
            st.download_button(
                "Tải CSV các bản ghi thuộc nhóm trùng",
                data=grouped_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="dupdetect_duplicate_groups.csv",
                mime="text/csv",
            )
        else:
            st.success("Không phát hiện cặp trùng nào ở ngưỡng hiện tại.")

        with st.expander("Xem toàn bộ dữ liệu đã chuẩn hóa"):
            st.dataframe(
                pd.DataFrame(
                    [
                        {"ID": row.record_id, "Tiêu đề": row.title, "Nội dung": row.content}
                        for row in records
                    ]
                ),
                use_container_width=True,
                hide_index=True,
            )
    else:
        st.info("Chọn dữ liệu ở thanh bên trái rồi nhấn **Phân tích trùng lặp**.")
        st.markdown(
            "Bộ demo đi kèm gồm các tài liệu có bản sao chính xác, bản sao chỉnh sửa và tài liệu độc lập."
        )

with query_tab:
    st.subheader("F2 · Truy vấn tài liệu tương tự (MinHash / SimHash)")
    query_text = st.text_area(
        "Nhập nội dung cần truy vấn",
        value="Hệ thống phát hiện tài liệu trùng lặp tiếng Việt",
        height=100,
    )
    q_col1, q_col2, q_col3 = st.columns(3)
    with q_col1:
        q_method = st.selectbox("Thuật toán", ["MinHash (Jaccard)", "SimHash (Cosine)"])
    with q_col2:
        q_threshold = st.slider("Ngưỡng τ", 0.0, 1.0, 0.4, 0.05, key="f2_threshold")
    with q_col3:
        q_k = st.number_input("Kích thước k-shingle", min_value=1, max_value=10, value=3, key="f2_k")

    if st.button("Tìm tài liệu tương tự", type="primary"):
        if not rows:
            st.warning("Chưa có dữ liệu kho tài liệu ở thanh bên trái.")
        elif not query_text.strip():
            st.warning("Vui lòng nhập nội dung cần truy vấn.")
        elif use_rest_api:
            try:
                docs_payload = [
                    {
                        "doc_id": rec.record_id,
                        "content": rec.content or "(rỗng)",
                    }
                    for rec in standard_records
                ]
                requests.post(f"{api_base_url}/api/v1/documents/upload", json=docs_payload, timeout=10).raise_for_status()
                method_key = "minhash" if q_method.startswith("MinHash") else "simhash"
                resp = requests.post(
                    f"{api_base_url}/api/v1/query/similar",
                    json={"text": query_text, "threshold": q_threshold, "method": method_key, "shingle_k": int(q_k)},
                    timeout=10,
                )
                resp.raise_for_status()
                api_matches = resp.json().get("matches", [])
                if api_matches:
                    st.dataframe(
                        pd.DataFrame(
                            [{"ID": m["doc_id"], "Độ tương đồng": m["score"], "Chi tiết (API)": m["explanation"]} for m in api_matches]
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.info(f"Không có tài liệu nào đạt ngưỡng τ ≥ {q_threshold:.2f}.")
            except Exception as exc:
                st.error(f"Lỗi kết nối FastAPI ({api_base_url}): {exc}")
        else:
            q_shingles = shingle_text(query_text, k=int(q_k))
            q_tokens = normalize_vietnamese(query_text).split()
            q_mh = minhash(q_shingles, num_hashes=128, seed=42)
            q_sh = simhash_signature(q_tokens)
            results = []
            for idx, raw_row in enumerate(rows):
                content = " ".join(str(v) for v in raw_row.values() if v is not None)
                doc_id = str(raw_row.get("id", f"DOC-{idx + 1}"))
                doc_shingles = shingle_text(content, k=int(q_k))
                if q_method.startswith("MinHash"):
                    doc_mh = minhash(doc_shingles, num_hashes=128, seed=42)
                    score = estimate_jaccard(q_mh, doc_mh)
                    detail = f"Exact Jaccard={core_jaccard(q_shingles, doc_shingles):.4f}"
                else:
                    doc_sh = simhash_signature(normalize_vietnamese(content).split())
                    dist = hamming_distance(q_sh, doc_sh)
                    score = simhash_cosine_estimate(q_sh, doc_sh)
                    detail = f"Hamming={dist}/64"
                if score >= q_threshold:
                    results.append(
                        {
                            "ID": doc_id,
                            "Độ tương đồng": round(score, 4),
                            "Chi tiết": detail,
                            "Nội dung": content[:140],
                        }
                    )
            results.sort(key=lambda r: r["Độ tương đồng"], reverse=True)
            if results:
                st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
            else:
                st.info(f"Không có tài liệu nào đạt ngưỡng τ ≥ {q_threshold:.2f}.")

with bloom_tab:
    st.subheader("F4 · Kiểm tra nhanh bằng bộ lọc Bloom Filter")
    bloom_item = st.text_input(
        "Nhập chuỗi hoặc nội dung cần kiểm tra trong kho",
        value=str(rows[0].get("content", "")) if rows else "Đại học Việt Nhật Hà Nội",
    )
    bf_col1, bf_col2 = st.columns(2)
    with bf_col1:
        bf_fp_target = st.selectbox("Tỉ lệ false positive mục tiêu", [0.001, 0.01, 0.05], index=1)
    with bf_col2:
        bf_cap = st.number_input("Dung lượng kỳ vọng (n)", min_value=10, max_value=100_000, value=1000)

    if st.button("Kiểm tra với Bloom Filter", type="primary"):
        bf = BloomFilter.from_capacity(expected_items=int(bf_cap), false_positive_rate=float(bf_fp_target))
        for raw_row in rows:
            for val in raw_row.values():
                if val is not None and str(val).strip():
                    bf.add(normalize_vietnamese(str(val)))
            joined = " ".join(str(v) for v in raw_row.values() if v is not None)
            bf.add(normalize_vietnamese(joined))
        norm_query = normalize_vietnamese(bloom_item)
        if use_rest_api:
            try:
                docs_payload = [
                    {
                        "doc_id": rec.record_id,
                        "content": rec.content or "(rỗng)",
                    }
                    for rec in standard_records
                ]
                requests.post(f"{api_base_url}/api/v1/documents/upload", json=docs_payload, timeout=10).raise_for_status()
                b_resp = requests.post(f"{api_base_url}/api/v1/bloom/check", json={"item": bloom_item}, timeout=10)
                b_resp.raise_for_status()
                b_data = b_resp.json()
                present = bool(b_data["probably_present"])
                display_bit_size = int(b_data.get("bit_size", bf.bit_size))
                display_num_hashes = int(b_data.get("num_hashes", bf.num_hashes))
                display_fp_rate = float(b_data.get("theoretical_fp_rate", bf.theoretical_fp_rate()))
                st.caption(f"FastAPI response: {b_data['explanation']}")
            except Exception as exc:
                st.error(f"Lỗi kết nối FastAPI ({api_base_url}): {exc}")
                present = bf.contains(norm_query)
                display_bit_size = bf.bit_size
                display_num_hashes = bf.num_hashes
                display_fp_rate = bf.theoretical_fp_rate()
        else:
            present = bf.contains(norm_query)
            display_bit_size = bf.bit_size
            display_num_hashes = bf.num_hashes
            display_fp_rate = bf.theoretical_fp_rate()
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Kết quả", "Có thể tồn tại" if present else "Chắc chắn KHÔNG có")
        m2.metric("Kích thước bit", f"{display_bit_size:,}")
        m3.metric("Số hàm băm (k)", display_num_hashes)
        m4.metric("FP lý thuyết", f"{display_fp_rate:.6f}")
        st.markdown(_render_bloom_bit_array(bf, norm_query), unsafe_allow_html=True)
        if present:
            st.warning("Bloom Filter trả về **Có thể tồn tại** (không bao giờ âm tính giả).")
        else:
            st.success("Bloom Filter trả về **Chắc chắn KHÔNG tồn tại** trong kho.")

with code_tab:
    st.subheader("F5/F6 · So sánh bài tập lập trình (Winnowing)")
    cc_col1, cc_col2, cc_col3 = st.columns(3)
    with cc_col1:
        code_lang = st.selectbox("Ngôn ngữ", ["python", "c", "cpp"])
    with cc_col2:
        code_k = st.slider("k-gram", 2, 12, 5, key="code_k")
    with cc_col3:
        code_w = st.slider("Cửa sổ Winnowing (w)", 1, 10, 4, key="code_w")

    default_py_a = "# Tinh tong\ndef sum_list(nums):\n    total = 0\n    for x in nums:\n        total += x\n    return total\n"
    default_py_b = "def cong_mang(arr):\n    # comment khac\n    s = 0\n    for item in arr:\n        s += item\n    return s\n"
    src_col1, src_col2 = st.columns(2)
    with src_col1:
        source_a = st.text_area("Bài nộp A", value=default_py_a, height=180)
    with src_col2:
        source_b = st.text_area("Bài nộp B", value=default_py_b, height=180)

    if st.button("So sánh mã nguồn", type="primary"):
        if use_rest_api:
            try:
                c_resp = requests.post(
                    f"{api_base_url}/api/v1/code/compare",
                    json={
                        "language": code_lang,
                        "source_a": source_a,
                        "source_b": source_b,
                        "k_gram": int(code_k),
                        "window_w": int(code_w),
                    },
                    timeout=10,
                )
                c_resp.raise_for_status()
                st.caption(f"FastAPI response: {c_resp.json()['explanation']}")
            except Exception as exc:
                st.error(f"Lỗi kết nối FastAPI ({api_base_url}): {exc}")
        cmp_res = compare_code_sources(
            source_a,
            source_b,
            language=code_lang,
            k_gram=int(code_k),
            window_w=int(code_w),
        )
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Độ tương đồng", f"{cmp_res.similarity:.4f}")
        c2.metric("Vân tay chung", cmp_res.matched_fingerprints)
        c3.metric("Vân tay A", cmp_res.total_fingerprints_a)
        c4.metric("Vân tay B", cmp_res.total_fingerprints_b)

        hl_a, hl_b = st.columns(2)
        matched_raw_words = {
            tok for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", source_a)
            if tok in set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", source_b))
        }
        with hl_a:
            st.markdown(_render_code_diff_panel("YOUR SUBMISSION (Bài nộp A)", source_a, matched_raw_words), unsafe_allow_html=True)
        with hl_b:
            st.markdown(_render_code_diff_panel("MATCHED SOURCE (Bài nộp B)", source_b, matched_raw_words), unsafe_allow_html=True)
        with st.expander("Xem chuỗi Token chuẩn hóa & Winnowing"):
            t_col1, t_col2 = st.columns(2)
            with t_col1:
                st.markdown(
                    f'<div style="border:1px solid #cbd5e1;border-radius:6px;padding:10px;line-height:1.8;">{_highlight_code_tokens_html(cmp_res.tokens_a, set(cmp_res.matched_token_indices_a))}</div>',
                    unsafe_allow_html=True,
                )
            with t_col2:
                st.markdown(
                    f'<div style="border:1px solid #cbd5e1;border-radius:6px;padding:10px;line-height:1.8;">{_highlight_code_tokens_html(cmp_res.tokens_b, set(cmp_res.matched_token_indices_b))}</div>',
                    unsafe_allow_html=True,
                )

with experiment_tab:
    st.subheader("Đo thời gian và bộ nhớ: tối ưu so với brute-force")
    st.markdown(
        "Dữ liệu được sinh ngẫu nhiên có kiểm soát bằng seed. Hai phương pháp được chạy trên cùng một tập dữ liệu; "
        "chương trình kiểm tra kết quả cặp trùng phải giống nhau trước khi ghi nhận số đo."
    )
    exp_col1, exp_col2, exp_col3 = st.columns(3)
    with exp_col1:
        sizes = st.multiselect("Kích thước tập dữ liệu", [50, 100, 250, 500, 750, 1000], default=[100, 250, 500])
    with exp_col2:
        seed = st.number_input("Seed", min_value=0, max_value=2_147_483_647, value=42, step=1)
    with exp_col3:
        duplicate_rate = st.slider("Tỷ lệ bản sao sinh thêm", 0.05, 0.50, 0.20, 0.05)
    experiment_threshold = st.slider("Ngưỡng cho thực nghiệm", 0.30, 1.00, 0.75, 0.05, key="experiment_threshold")
    if st.button("Chạy benchmark", type="primary", disabled=not sizes):
        with st.spinner("Đang sinh dữ liệu và đo đạc..."):
            try:
                benchmark_rows = run_benchmark(
                    sizes=sizes,
                    threshold=experiment_threshold,
                    duplicate_rate=duplicate_rate,
                    seed=int(seed),
                    repeats=2,
                )
                st.session_state["benchmark"] = benchmark_rows
                st.session_state["benchmark_config"] = {
                    "sizes": sizes,
                    "seed": int(seed),
                    "duplicate_rate": duplicate_rate,
                    "threshold": experiment_threshold,
                }
            except Exception as exc:
                st.error(f"Benchmark thất bại: {exc}")

    benchmark_rows = st.session_state.get("benchmark")
    if benchmark_rows:
        benchmark_df = pd.DataFrame(benchmark_rows)
        st.dataframe(benchmark_df, use_container_width=True, hide_index=True)
        st.markdown("**Thời gian thực thi (ms)**")
        st.line_chart(benchmark_df.set_index("records")[["optimized_ms", "brute_force_ms"]])
        st.markdown("**Bộ nhớ cấp phát đỉnh (KiB, đo bằng `tracemalloc`)**")
        st.line_chart(benchmark_df.set_index("records")[["optimized_peak_kb", "brute_force_peak_kb"]])
        st.markdown("**Hệ số tăng tốc**")
        st.bar_chart(benchmark_df.set_index("records")[["speedup"]])
        st.download_button(
            "Tải kết quả benchmark CSV",
            data=benchmark_df.to_csv(index=False).encode("utf-8-sig"),
            file_name="dupdetect_benchmark.csv",
            mime="text/csv",
        )
        st.caption(
            "Lưu ý: thời gian và bộ nhớ phụ thuộc phần cứng, phiên bản Python và tải hệ thống. "
            "tracemalloc đo bộ nhớ cấp phát bởi Python, không phải toàn bộ RSS của tiến trình."
        )
    else:
        st.info("Chọn các kích thước dữ liệu rồi nhấn **Chạy benchmark** để tạo bảng và biểu đồ.")

with qa_tab:
    st.subheader("Kiểm thử đột biến (Mutation testing)")
    st.write(
        "Bộ QA tạo các phiên bản lỗi có chủ đích (mutant) như bỏ chuẩn hóa chữ hoa/thường, "
        "đổi điều kiện ngưỡng, bỏ sót candidate và không hợp nhất nhóm bắc cầu. "
        "Một mutant bị **KILLED** khi kiểm tra kỳ vọng phát hiện được sai khác."
    )
    if st.button("Chạy mutation tests"):
        st.session_state["mutation_result"] = run_mutation_tests()
    mutation_result = st.session_state.get("mutation_result")
    if mutation_result:
        st.metric(
            "Mutation score",
            f"{mutation_result['killed']}/{mutation_result['total']} ({mutation_result['mutation_score'] * 100:.0f}%)",
        )
        st.dataframe(pd.DataFrame(mutation_result["results"]), use_container_width=True, hide_index=True)
    st.markdown("#### Chạy unit tests ở terminal")
    st.code("python -m pytest -q", language="bash")
    st.caption("Unit tests kiểm tra chuẩn hóa, Jaccard, ngưỡng biên, tính tương đương với brute-force và gom nhóm.")

with guide_tab:
    st.subheader("Giới thiệu")
    st.write(
        "DupDetect là bản triển khai minh họa cho bài toán phát hiện tài liệu trùng lặp và hợp nhất bản ghi. "
        "Ứng dụng nhận CSV/JSON/JSONL, chuẩn hóa trường nội dung, phát hiện các cặp vượt ngưỡng tương đồng, "
        "gom chúng thành nhóm và giải thích bằng token chung cùng điểm Jaccard."
    )
    st.subheader("Cách dùng nhanh")
    st.markdown(
        "1. Tải file CSV, JSON hoặc JSONL; hoặc chọn dữ liệu minh họa.\n"
        "2. Chọn đúng cột nội dung; tùy chọn cột ID và tiêu đề.\n"
        "3. Điều chỉnh ngưỡng Jaccard. Ngưỡng cao yêu cầu nội dung giống nhau nhiều hơn.\n"
        "4. Chọn Inverted Index hoặc Brute-force rồi nhấn **Phân tích trùng lặp**.\n"
        "5. Xem cặp trùng, giải thích, nhóm liên thông và tải CSV kết quả.\n"
        "6. Mở tab **Thực nghiệm R5/R8** để benchmark và tab **Kiểm thử QA** để chạy mutation tests."
    )
    st.subheader("Quy ước thuật toán hiện tại")
    st.markdown(
        "- Văn bản được chuẩn hóa Unicode NFKC, chuyển chữ thường, tách token và bỏ dấu câu.\n"
        "- Độ tương đồng: `J(A,B) = |A ∩ B| / |A ∪ B|`. Cặp được coi là trùng khi `J(A,B) >= threshold`.\n"
        "- Inverted Index sinh ứng viên từ các token xuất hiện ở nhiều tài liệu, sau đó vẫn xác minh bằng Jaccard.\n"
        "- Các cặp tạo thành đồ thị; Union-Find gom thành thành phần liên thông. Vì vậy, nhóm có tính bắc cầu."
    )

st.divider()
st.caption("DupDetect · Đề tài 06 · Toán rời rạc")
