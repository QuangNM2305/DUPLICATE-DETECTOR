"""Sample demonstration script for Member 2's DupDetect algorithm module."""

from __future__ import annotations

import json

from src.algorithms import (
    detect_duplicates,
    detect_duplicates_brute_force,
    detect_structured_duplicates,
)
from src.optimization import detect_duplicates_optimized


def main() -> None:
    """Run sample text and structured duplicate detection demos."""
    text_docs = [
        "Hệ thống phát hiện tài liệu trùng lặp sử dụng thuật toán MinHash và LSH",
        "Hệ thống phát hiện tài liệu trùng lặp sử dụng thuật toán MinHash và LSH!",
        "Hệ thống phát hiện tài liệu trùng lặp sử dụng thuật toán MinHash và LSH!!",
        "Báo cáo thời tiết nhiệt đới gió mùa ở miền Bắc Việt Nam",
    ]

    print("=== Text Pipeline (LSH) ===")
    print(json.dumps(detect_duplicates(text_docs, threshold=0.8), indent=2, ensure_ascii=False))

    print("\n=== Text Pipeline (Optimized) ===")
    print(
        json.dumps(
            detect_duplicates_optimized(text_docs, threshold=0.8),
            indent=2,
            ensure_ascii=False,
        )
    )

    print("\n=== Text Pipeline (Brute-Force Baseline) ===")
    print(
        json.dumps(
            detect_duplicates_brute_force(text_docs, threshold=0.8),
            indent=2,
            ensure_ascii=False,
        )
    )

    structured_records = [
        {"city": "Hanoi", "name": "Nguyễn Văn An"},
        {"city": "hanoi", "name": "Nguyễn Văn Anh"},
        {"city": "HCMC", "name": "Nguyễn Văn An"},
        {"city": "Hanoi", "name": "Trần Thị Bình"},
    ]
    print("\n=== Structured Pipeline (Exact Blocking + Jaro-Winkler) ===")
    print(
        json.dumps(
            detect_structured_duplicates(
                structured_records,
                blocking_key="city",
                compare_field="name",
                threshold=0.9,
                method="jaro_winkler",
            ),
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
