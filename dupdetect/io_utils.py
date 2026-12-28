"""Input parsing and record-field mapping helpers."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

CONTENT_CANDIDATES = ("content", "text", "body", "document", "description", "abstract")
TITLE_CANDIDATES = ("title", "name", "subject", "filename")
ID_CANDIDATES = ("id", "record_id", "doc_id", "document_id", "key")


def load_records(filename: str, file_bytes: bytes) -> list[dict[str, Any]]:
    """Load CSV, JSON array/object, or JSON Lines into a list of dictionaries."""
    suffix = Path(filename).suffix.lower()
    text = file_bytes.decode("utf-8-sig")
    if suffix == ".csv":
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise ValueError("CSV không có hàng tiêu đề hoặc file đang rỗng.")
        return [dict(row) for row in reader]
    if suffix in {".jsonl", ".ndjson"}:
        rows = []
        for line_number, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"JSONL lỗi tại dòng {line_number}: {exc.msg}") from exc
            rows.append(value if isinstance(value, dict) else {"content": str(value)})
        return rows
    if suffix == ".json":
        value = json.loads(text)
        if isinstance(value, list):
            return [item if isinstance(item, dict) else {"content": str(item)} for item in value]
        if isinstance(value, dict):
            nested = value.get("records", value.get("documents"))
            if isinstance(nested, list):
                return [item if isinstance(item, dict) else {"content": str(item)} for item in nested]
            return [value]
        raise ValueError("JSON cần là một mảng bản ghi hoặc object chứa 'records'.")
    raise ValueError("Định dạng chưa hỗ trợ. Hãy dùng CSV, JSON hoặc JSONL.")


def infer_fields(rows: list[dict[str, Any]]) -> dict[str, str | None]:
    """Guess ID/title/content columns; content can be mapped manually in the UI."""
    if not rows:
        return {"id": None, "title": None, "content": None}
    keys = list(rows[0].keys())
    lower_map = {str(key).lower(): str(key) for key in keys}
    content = next((lower_map[name] for name in CONTENT_CANDIDATES if name in lower_map), None)
    title = next((lower_map[name] for name in TITLE_CANDIDATES if name in lower_map), None)
    record_id = next((lower_map[name] for name in ID_CANDIDATES if name in lower_map), None)
    if content is None:
        excluded = {title, record_id, None}
        content = next((key for key in keys if key not in excluded), None)
    return {"id": record_id, "title": title, "content": content}


def map_rows_to_records(
    rows: list[dict[str, Any]],
    content_field: str,
    id_field: str | None = None,
    title_field: str | None = None,
) -> list[dict[str, str]]:
    """Map arbitrary source columns to the stable DupDetect schema."""
    if not content_field:
        raise ValueError("Bạn cần chọn cột nội dung (content/text/body...).")
    mapped: list[dict[str, str]] = []
    for index, row in enumerate(rows):
        raw_content = row.get(content_field)
        if raw_content is None:
            content = ""
        elif isinstance(raw_content, (dict, list)):
            content = json.dumps(raw_content, ensure_ascii=False, sort_keys=True)
        else:
            content = str(raw_content)
        raw_id = row.get(id_field) if id_field else None
        raw_title = row.get(title_field) if title_field else None
        mapped.append(
            {
                "id": str(raw_id).strip() if raw_id is not None and str(raw_id).strip() else f"R{index + 1:04d}",
                "title": "" if raw_title is None else str(raw_title),
                "content": content,
            }
        )
    return mapped
