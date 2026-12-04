import json
from pathlib import Path

from app.services.seo_rules import analyse_page


def run_evaluations() -> dict[str, object]:
    cases = json.loads((Path(__file__).parent / "dataset.json").read_text(encoding="utf-8"))
    results = []
    for case in cases:
        actual = {item.rule_id for item in analyse_page(case["crawl"])}
        expected = set(case["expected_rule_ids"])
        results.append({"id": case["id"], "passed": expected.issubset(actual), "expected": sorted(expected), "actual": sorted(actual)})
    return {"dataset_version": "v1", "total": len(results), "passed": sum(item["passed"] for item in results), "results": results}
