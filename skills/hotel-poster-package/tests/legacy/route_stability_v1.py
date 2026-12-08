#!/usr/bin/env python3
"""Superseded v1 route replay retained for historical inspection; not part of discovery."""
from __future__ import annotations

import copy
import importlib.util
import json
import pathlib
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
HARNESS = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-full-poster/scripts/poster_asset_harness.py"
CASES = pathlib.Path(__file__).with_name("route-golden-cases.json")
DEFAULT_REAL_PLAN = pathlib.Path.home() / "Downloads/雨崩慢山-full-poster/asset-plan.json"


def load_harness():
    harness_dir = str(HARNESS.parent)
    if harness_dir not in sys.path:
        sys.path.insert(0, harness_dir)
    spec = importlib.util.spec_from_file_location("package_route_harness", HARNESS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def mutation_errors(module: Any, base_plan: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    route = base_plan["modules"][0]["package_route"]
    mutations = []

    missing = copy.deepcopy(base_plan)
    del missing["modules"][0]["package_route"]["source_facts"]
    del missing["modules"][0]["package_route"]["source_facts_v2"]
    mutations.append(("missing-source-facts", missing, "source_facts_v2 is required"))

    bad_length = copy.deepcopy(base_plan)
    bad_length["modules"][0]["package_route"]["source_facts"]["prices_per_sku"] = [2, 2, 2]
    mutations.append(("price-count-length", bad_length, "prices_per_sku length must equal sku_count"))

    small_pool = copy.deepcopy(base_plan)
    small_pool["modules"][0]["package_route"]["ranked_candidates"] = ["J"]
    small_pool["modules"][0]["package_route"]["candidate_assessment"] = [
        item for item in route["candidate_assessment"] if str(item.get("layout", "")).upper() == "J"
    ]
    mutations.append(("shrunk-candidate-pool", small_pool, "ranked_candidates must contain every structurally compatible"))

    wrong_selected = copy.deepcopy(base_plan)
    wrong_selected["modules"][0]["package_route"]["selected_layout"] = "E"
    mutations.append(("selected-outside-pool", wrong_selected, "selected_layout must equal ranked_candidates[0]"))

    retired_status = copy.deepcopy(base_plan)
    retired_status["modules"][0]["package_route"]["candidate_assessment"][0]["status"] = "selected"
    mutations.append(("assessment-status-retired", retired_status, "status is retired"))

    wrong_rank = copy.deepcopy(base_plan)
    wrong_rank["modules"][0]["package_route"]["ranked_candidates"] = list(reversed(route["ranked_candidates"]))
    mutations.append(("selected-not-first-ranked", wrong_rank, "selected_layout must equal ranked_candidates[0]"))

    invalid_tier = copy.deepcopy(base_plan)
    invalid_tier["modules"][0]["package_route"]["source_facts_v2"]["grouping"]["dimension"] = "category"
    mutations.append(("tier-candidate-mismatch", invalid_tier, "expected tier_or_category"))

    for name, plan, expected in mutations:
        errors = module.validate_plan_shape(plan)
        if not any(expected in error for error in errors):
            failures.append(f"{name}: expected {expected!r}, got {errors}")
    return failures


def main() -> int:
    module = load_harness()
    suite = json.loads(CASES.read_text(encoding="utf-8"))
    failures: list[str] = []
    passed: list[str] = []
    for case in suite["cases"]:
        actual = sorted(module.derive_package_candidates(case["binding"], case["facts"]))
        expected = sorted(case["expected_candidates"])
        if actual != expected:
            failures.append(f"{case['id']}: candidates expected {expected}, got {actual}")
        elif case["expected_selected"] not in actual:
            failures.append(f"{case['id']}: selected {case['expected_selected']} is outside {actual}")
        else:
            passed.append(case["id"])

    real_plan_path = pathlib.Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else DEFAULT_REAL_PLAN
    if not real_plan_path.is_file():
        failures.append(f"real plan missing: {real_plan_path}")
    else:
        real_plan = json.loads(real_plan_path.read_text(encoding="utf-8"))
        route_errors = [error for error in module.validate_plan_shape(real_plan) if "package" in error.lower()]
        if route_errors:
            failures.extend(f"real-plan: {error}" for error in route_errors)
        else:
            passed.append("real-plan-rain-collapse-manshan")
        package_modules = [item for item in real_plan.get("modules", []) if str(item.get("id", "")).startswith("package-")]
        if package_modules:
            failures.extend(mutation_errors(module, {"version": real_plan.get("version", 1), "modules": [package_modules[0]], "preflight": real_plan.get("preflight", {})}))

    report = {
        "status": "passed" if not failures else "failed",
        "golden_cases": len(suite["cases"]),
        "negative_mutations": 7,
        "passed": passed,
        "failures": failures,
        "real_plan": str(real_plan_path),
    }
    report_path = real_plan_path.parent / "package-route-stability-report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
