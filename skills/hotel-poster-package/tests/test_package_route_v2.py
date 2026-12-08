#!/usr/bin/env python3
from __future__ import annotations

import copy
import importlib.util
import pathlib

MODEL = pathlib.Path(__file__).resolve().parents[1] / "scripts/package_route_model.py"
spec = importlib.util.spec_from_file_location("package_route_model_test", MODEL)
module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(module)
VALIDATOR = pathlib.Path(__file__).resolve().parents[1] / "scripts/validate_package_route_v2.py"
validator_spec = importlib.util.spec_from_file_location("package_route_validator_test", VALIDATOR)
validator = importlib.util.module_from_spec(validator_spec)
assert validator_spec.loader is not None
validator_spec.loader.exec_module(validator)


def base_facts():
    return {
        "version": 2,
        "package_groups": [{
            "id": "sku-1", "title": "房型A/房型B", "presentation": "title_with_prices",
            "prices": [{"id":"p1","label":"1晚999元"},{"id":"p2","label":"2晚1799元"}],
            "room_groups": [{"id":"r1","rooms":["房型A","房型B"],"price_refs":["p1","p2"]}],
        }],
        "benefits": {"scope":"shared_all"}, "rules": {"scope":"shared_all"},
        "grouping": {"dimension":"none"},
    }


def main() -> int:
    failures = []
    facts = base_facts()
    if module.relation_signature(facts) != "title_with_prices" or module.derive_candidates_v2(facts) != {"J","A","D"}:
        failures.append("package-v2-title-prices-pass")
    invalid = copy.deepcopy(facts)
    invalid["package_groups"][0]["room_groups"][0]["price_refs"] = ["missing"]
    if not module.validate_source_facts_v2(invalid):
        failures.append("package-v2-bad-price-ref-fail")
    missing_benefits = copy.deepcopy(facts)
    del missing_benefits["benefits"]
    if not any("benefits must be an explicit object" in error for error in module.validate_source_facts_v2(missing_benefits)):
        failures.append("package-v2-missing-benefits-object-fail")
    missing_rules = copy.deepcopy(facts)
    del missing_rules["rules"]
    if not any("rules must be an explicit object" in error for error in module.validate_source_facts_v2(missing_rules)):
        failures.append("package-v2-missing-rules-object-fail")
    explicit_none = copy.deepcopy(facts)
    explicit_none["benefits"] = {"scope":"none", "evidence_quote":"无套餐权益"}
    explicit_none["rules"] = {"scope":"none", "evidence_quote":"无使用规则"}
    if module.validate_source_facts_v2(explicit_none):
        failures.append("package-v2-explicit-none-pass")
    unsupported_none = copy.deepcopy(explicit_none)
    del unsupported_none["benefits"]["evidence_quote"]
    if not any("scope=none requires a source evidence_quote" in error for error in module.validate_source_facts_v2(unsupported_none)):
        failures.append("package-v2-unsupported-none-fail")
    more_options = copy.deepcopy(facts)
    more_options["package_groups"][0]["room_groups"][0]["rooms"].extend(["房型C","房型D"])
    if module.relation_signature(more_options) != "title_with_prices" or module.derive_candidates_v2(more_options) != {"J","A","D"}:
        failures.append("package-v2-room-options-do-not-change-relation-pass")
    mislabeled_tier = copy.deepcopy(facts)
    mislabeled_tier["package_groups"][0]["presentation"] = "explicit_room_groups"
    mislabeled_tier["grouping"] = {"dimension": "tier"}
    if not any("contradicts the relationship graph" in error for error in module.validate_source_facts_v2(mislabeled_tier)):
        failures.append("package-v2-single-room-group-all-prices-cannot-be-tier-fail")
    mixed = copy.deepcopy(facts)
    mixed["benefits"] = {
        "scope": "mixed",
        "shared_items": [{"label":"每日双人早餐", "evidence_quote":"每日双人早餐"}],
        "bindings": [{
            "id":"b-p2", "scope":"per_price", "price_refs":["p2"],
            "items":[{"label":"陶艺DIY体验", "evidence_quote":"陶艺DIY体验"}],
        }],
    }
    pdf_text = """套餐sku 01\n价格：1晚999元\n房型：房型A/房型B\n套餐sku 02\n价格：2晚1799元\n房型：房型A/房型B\n权益：陶艺DIY体验\n共同权益or单店权益 每日双人早餐\n使用政策 即日起可用"""
    ownership_errors, _ = validator.validate_benefit_ownership(mixed, pdf_text)
    html = '<div data-benefit-binding-id="b-p2" data-price-refs="p2"><p>陶艺DIY体验</p></div>'
    html_errors, _ = validator.validate_html_benefit_bindings(mixed, html)
    if ownership_errors or html_errors or module.relation_signature(mixed) != "multi_prices_same_room_group_side_benefits" or module.derive_candidates_v2(mixed) != {"M", "O", "B"} or module.rank_candidates_v2(mixed) != ["M", "B", "O"]:
        failures.append("package-v2-shared-plus-per-price-benefits-route-m-pass")
    mislabeled = copy.deepcopy(mixed)
    mislabeled["benefits"] = {"scope":"shared_all", "shared_items":[{"label":"每日双人早餐", "evidence_quote":"每日双人早餐"}], "bindings":[]}
    ownership_errors, _ = validator.validate_benefit_ownership(mislabeled, pdf_text)
    if not ownership_errors:
        failures.append("package-v2-sku-benefits-mislabeled-shared-fail")
    rule_facts = copy.deepcopy(facts)
    rule_facts["rules"] = {"scope":"shared_all", "items":[{"label":"即日起可用", "evidence_quote":"即日起可用"}]}
    rule_errors, _ = validator.validate_rule_ownership(rule_facts, pdf_text)
    if rule_errors:
        failures.append("package-v2-rule-evidence-pass")
    missing_rule_evidence = copy.deepcopy(rule_facts)
    missing_rule_evidence["rules"]["items"][0]["evidence_quote"] = "不存在的规则"
    rule_errors, _ = validator.validate_rule_ownership(missing_rule_evidence, pdf_text)
    if not rule_errors:
        failures.append("package-v2-rule-evidence-fail")
    html_errors, _ = validator.validate_html_benefit_bindings(mixed, '<div data-benefit-binding-id="b-p2" data-price-refs="p1">陶艺DIY体验</div>')
    if not html_errors:
        failures.append("package-v2-html-benefit-price-binding-fail")
    store = copy.deepcopy(facts)
    store["grouping"]["dimension"] = "store"
    second = copy.deepcopy(store["package_groups"][0])
    second["id"] = "sku-2"
    second["prices"] = [{"id":"p3","label":"1晚699元"}]
    second["room_groups"] = [{"id":"r2","rooms":["房型C"],"price_refs":["p3"]}]
    store["package_groups"].append(second)
    if "E" not in module.derive_candidates_v2(store) or module.rank_candidates_v2(store)[0] != "E":
        failures.append("package-v2-store-as-tier-e-pass")
    store_local = copy.deepcopy(store)
    store_local["benefits"] = {
        "scope":"per_package_group",
        "bindings":[
            {"id":"b1","scope":"per_package_group","package_group_refs":["sku-1"],"items":[{"label":"权益1","evidence_quote":"权益1"}]},
            {"id":"b2","scope":"per_package_group","package_group_refs":["sku-2"],"items":[{"label":"权益2","evidence_quote":"权益2"}]},
        ],
    }
    if module.rank_candidates_v2(store_local)[0] != "H-STORE-HEADER":
        failures.append("package-v2-store-header-local-benefits-pass")
    h_assets = module.default_family_assets("H")
    store_header_assets = module.default_family_assets("H-STORE-HEADER")
    if [path.name for path in h_assets] != ["package-H-heikuang.html"] or [path.name for path in store_header_assets] != ["package-H-store-header.html"]:
        failures.append("package-v2-exact-layout-family-map-pass")
    one_price_room_list = {
        "version": 2,
        "package_groups": [{
            "id":"single", "title":"泰顺空山隐民宿", "presentation":"explicit_room_groups",
            "prices":[{"id":"p1","label":"2晚1688元起"}],
            "room_groups":[{"id":"rooms","rooms":["5号山中","1号旧林","10号晴原"],"price_refs":["p1"]}],
        }],
        "benefits":{"scope":"per_package_group","bindings":[{"id":"b1","scope":"per_package_group","package_group_refs":["single"],"items":[{"label":"精选双人早餐","evidence_quote":"精选双人早餐"}]}]},
        "rules":{"scope":"shared_all"}, "grouping":{"dimension":"none"},
    }
    if module.relation_signature(one_price_room_list) != "one_price_room_list" or module.rank_candidates_v2(one_price_room_list) != ["L", "E"]:
        failures.append("package-v2-one-price-room-list-precedes-benefit-container-pass")
    print({"status":"passed" if not failures else "failed","failures":failures})
    return 0 if not failures else 2


def load_tests(loader, tests, pattern):
    """Run this script's original cases, including its failure exit status."""
    import unittest

    def run_existing_cases():
        result = main()
        if result not in (None, 0):
            raise AssertionError(f"test_package_route_v2.py: regression exit status {result}")

    tests.addTest(unittest.FunctionTestCase(run_existing_cases, description=__name__))
    return tests


if __name__ == "__main__": raise SystemExit(main())
