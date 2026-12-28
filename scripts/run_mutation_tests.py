from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dupdetect.mutation_testing import run_mutation_tests


if __name__ == "__main__":
    result = run_mutation_tests()
    for item in result["results"]:
        print(f"{item['status']:8} {item['mutant']}")
    print(
        f"Mutation score: {result['killed']}/{result['total']} "
        f"({result['mutation_score'] * 100:.1f}%)"
    )
    raise SystemExit(0 if result["killed"] == result["total"] else 1)
