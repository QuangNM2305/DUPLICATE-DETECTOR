from dupdetect.io_utils import infer_fields, load_records, map_rows_to_records


def test_load_json_records():
    rows = load_records("data.json", b'[{"doc_id": "x1", "text": "hello"}]')
    assert rows == [{"doc_id": "x1", "text": "hello"}]


def test_infer_and_map_fields():
    rows = [{"doc_id": 1, "name": "One", "text": "hello world"}]
    fields = infer_fields(rows)
    assert fields == {"id": "doc_id", "title": "name", "content": "text"}
    mapped = map_rows_to_records(rows, "text", "doc_id", "name")
    assert mapped[0] == {"id": "1", "title": "One", "content": "hello world"}
