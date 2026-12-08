#!/usr/bin/env python3
from __future__ import annotations

import copy
import importlib.util
import json
import pathlib
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "scripts/validate_package_route_v2.py"
MODEL = ROOT / "scripts/package_route_model.py"
MODEL_SPEC = importlib.util.spec_from_file_location("route_model_fixture", MODEL)
MODEL_MODULE = importlib.util.module_from_spec(MODEL_SPEC)
assert MODEL_SPEC.loader is not None
MODEL_SPEC.loader.exec_module(MODEL_MODULE)
PDF_TEXT = """套餐sku 1
测试套餐
价格：599元1晚、999元2晚
房型：测试房型
共同权益or单店权益
早餐
使用政策
有效期内使用
"""


def run_validator(plan: pathlib.Path, report: pathlib.Path, pdf: pathlib.Path) -> int:
    spec = importlib.util.spec_from_file_location("route_validator", VALIDATOR)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    import sys
    old = sys.argv
    module.extract_pdf_text = lambda _: PDF_TEXT
    sys.argv = [str(VALIDATOR), "--pdf", str(pdf), "--plan", str(plan), "--report", str(report)]
    try:
        return module.main()
    finally:
        sys.argv = old


def test_package_independent_route_pass(base: dict, module_index: int, pdf: pathlib.Path, tmp: pathlib.Path) -> bool:
    good = tmp / "good.json"
    good.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    return run_validator(good, tmp / "good-report.json", pdf) == 0


def test_package_independent_route_wrong_selected_fail(base: dict, module_index: int, pdf: pathlib.Path, tmp: pathlib.Path) -> bool:
    bad = copy.deepcopy(base)
    bad["modules"][module_index]["package_route"]["selected_layout"] = "E"
    bad_path = tmp / "bad.json"
    bad_path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
    return run_validator(bad_path, tmp / "bad-report.json", pdf) != 0


def test_package_shared_benefits_missing_facts_fail(base: dict, module_index: int, pdf: pathlib.Path, tmp: pathlib.Path) -> bool:
    bad = copy.deepcopy(base)
    bad["modules"][module_index]["package_route"]["source_facts_v2"]["benefits"]["shared_items"] = []
    bad_path = tmp / "missing-shared-items.json"
    bad_path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
    return run_validator(bad_path, tmp / "missing-shared-items-report.json", pdf) != 0


def main() -> int:
    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        pdf = tmp_path / "source.pdf"
        pdf.write_bytes(b"%PDF-fixture")
        facts = {
            "version": 2,
            "package_groups": [{
                "id": "g1", "title": "测试套餐", "presentation": "explicit_room_groups",
                "prices": [{"id": "p1", "label": "599元1晚"}, {"id": "p2", "label": "999元2晚"}],
                "room_groups": [{"id": "r1", "rooms": ["测试房型"], "price_refs": ["p1", "p2"]}],
            }],
            "benefits": {"scope": "shared_all", "shared_items": [{"label": "早餐", "evidence_quote": "早餐"}]},
            "rules": {"scope": "shared_all", "items": [{"label": "有效期内使用", "evidence_quote": "有效期内使用"}]},
            "grouping": {"dimension": "none"},
            "source_evidence": [{"quote": "测试套餐"}],
        }
        base = {"modules": [{"id": "package-main", "package_route": {
            "source_facts_v2": facts,
            "relation_signature": "multi_prices_same_room_group",
            "ranked_candidates": ["A", "D", "C", "F"],
            "candidate_assessment": MODEL_MODULE.candidate_assessment_v2(facts),
            "selected_layout": "A",
        }}]}
        module_index = 0
        if not test_package_independent_route_pass(base, module_index, pdf, tmp_path):
            failures.append("package-independent-route-pass: valid v2 relationship route was rejected")
        if not test_package_independent_route_wrong_selected_fail(base, module_index, pdf, tmp_path):
            failures.append("package-independent-route-wrong-selected-fail: wrong selected layout was accepted")
        if not test_package_shared_benefits_missing_facts_fail(base, module_index, pdf, tmp_path):
            failures.append("package-benefit-ownership-shared-items-missing-fail: missing shared benefit facts were accepted")
        amended = copy.deepcopy(base)
        updated = amended['modules'][0]['package_route']['source_facts_v2']
        updated['package_groups'][0]['prices'][0]['label'] = '589元1晚'
        updated['source_evidence'].append({'field': 'price', 'quote': '589元1晚'})
        updated['source_amendments'] = [{
            'target': '/package_groups/0/prices/0/label', 'context': '价格：599元1晚、999元2晚',
            'before': '599元1晚', 'after': '589元1晚', 'source': 'user-current-turn',
            'instruction_ref': 'fixture-task/turn-2', 'instruction_quote': '单晚改为589元，两晚不变',
        }]
        amended_path = tmp_path / 'amended.json'
        amended_path.write_text(json.dumps(amended, ensure_ascii=False), encoding='utf-8')
        report = tmp_path / 'amended-report.json'
        if run_validator(amended_path, report, pdf) != 0 or len(json.loads(report.read_text()).get('applied_amendments', [])) != 1:
            failures.append('package-approved-field-amendment-entrypoint-failed')
        updated['package_groups'][0]['prices'][1]['label'] = '989元2晚'
        amended_path.write_text(json.dumps(amended, ensure_ascii=False), encoding='utf-8')
        if run_validator(amended_path, report, pdf) == 0:
            failures.append('package-unapproved-adjacent-price-was-accepted')
    print({"status":"passed" if not failures else "failed", "failures":failures})
    return 0 if not failures else 2


def load_tests(loader, tests, pattern):
    """Run this script's original cases, including its failure exit status."""
    import unittest

    def run_existing_cases():
        result = main()
        if result not in (None, 0):
            raise AssertionError(f"test_route_validator.py: regression exit status {result}")

    tests.addTest(unittest.FunctionTestCase(run_existing_cases, description=__name__))
    return tests


if __name__ == "__main__":
    raise SystemExit(main())
