#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import json
import pathlib
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch


ROOT = pathlib.Path(__file__).parents[1]
HARNESS_PATH = ROOT / "scripts/package_demo_harness.py"
SPEC = importlib.util.spec_from_file_location("package_demo_harness_tested", HARNESS_PATH)
assert SPEC and SPEC.loader
HARNESS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HARNESS)


FACTS = {
    "version": 2,
    "package_groups": [{
        "id": "g1", "title": "测试房型", "presentation": "explicit_room_groups",
        "prices": [{"id": "p1", "label": "1晚599元起"}, {"id": "p2", "label": "2晚998元起"}],
        "room_groups": [{"id": "r1", "rooms": ["测试大床房"], "price_refs": ["p1", "p2"]}]
    }],
    "benefits": {"scope": "shared_all", "shared_items": []},
    "rules": {"scope": "shared_all", "items": [{"label": "有效期内使用", "evidence_quote": "有效期内使用"}]},
    "grouping": {"dimension": "none"}
}


class PackageDemoHarnessTest(unittest.TestCase):
    def make_plan(self, root: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path]:
        pdf = root / "source.pdf"; pdf.write_bytes(b"%PDF-test")
        html = root / "demo.html"
        candidates = HARNESS.ROUTE.rank_candidates_v2(FACTS)
        assets = [str((HARNESS.ASSETS / HARNESS.LAYOUT_ASSETS[name]).resolve()) for name in candidates]
        plan = {
            "version": 2, "style_variant": "default", "source_pdf": str(pdf), "source_facts_v2": FACTS,
            "route": {},
            "target_html": str(html), "theme_adaptable_properties": ["color", "background-color"], "property_overrides": []
        }
        self.assertEqual(HARNESS.materialize_route(plan), [])
        plan_path = root / "plan.json"; plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        return plan_path, html

    def test_route_uses_registered_oriental_family_asset(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw))
            plan = json.loads(plan_path.read_text())
            layout = plan["route"]["selected_layout"]
            expected = HARNESS.ROUTE.registered_family_asset(layout, "oriental")
            self.assertIsNotNone(expected)
            plan["style_variant"] = "oriental"
            plan["selected_asset"] = str(expected)
            self.assertEqual(HARNESS.route_errors(plan), [])

    def test_freeze_uses_registered_oriental_family_core(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw))
            plan = json.loads(plan_path.read_text())
            layout = plan["route"]["selected_layout"]
            expected = HARNESS.ROUTE.registered_family_asset(layout, "oriental")
            self.assertIsNotNone(expected)
            plan["style_variant"] = "oriental"
            plan["selected_asset"] = str(expected)
            plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(HARNESS.freeze(plan_path), 0)
            frozen = json.loads(plan_path.read_text())["frozen"]
            self.assertEqual(frozen["core_classes_source"], "selected-asset-role-roots")
            selected_html = pathlib.Path(plan["selected_asset"]).read_text(encoding="utf-8")
            expected_core, _ = HARNESS.selected_asset_core_classes(
                selected_html, layout, "oriental", plan["source_facts_v2"]
            )
            self.assertEqual(frozen["core_classes"], expected_core)

    def test_oriental_b_core_is_derived_from_b_asset_not_generic_list(self) -> None:
        asset = HARNESS.ROUTE.registered_family_asset("B", "oriental")
        self.assertIsNotNone(asset)
        core, source = HARNESS.selected_asset_core_classes(
            asset.read_text(encoding="utf-8"), "B", "oriental", FACTS
        )
        self.assertEqual(source, "selected-asset-role-roots")
        self.assertIn("oriental-price-table", core)
        self.assertIn("oriental-benefits", core)
        self.assertIn("oriental-rules", core)
        self.assertNotIn("table", core)

    def test_structure_keeps_deep_classes(self) -> None:
        asset = '''<div class="card" data-package-role="price-room"><div class="row"><div class="col"><div class="deep"><span class="leaf">x</span></div></div></div></div>'''
        facts = {"benefits":{"scope":"none"}, "rules":{"scope":"none"}}
        core, _ = HARNESS.selected_asset_core_classes(asset, "H", "default", facts)
        self.assertIn("leaf", core)
        signatures = HARNESS.selected_asset_structure(asset, facts)
        self.assertFalse(HARNESS.structure_errors(asset, signatures))

    def test_structure_rejects_flattened_siblings(self) -> None:
        asset = '''<div class="card" data-package-role="price-room"><div class="row"><div class="room-col"></div><div class="price-col"></div></div></div>'''
        flattened = '''<div class="card" data-package-role="price-room"><div class="row"><div class="room-col"></div></div><div class="price-col"></div></div>'''
        facts = {"benefits":{"scope":"none"}, "rules":{"scope":"none"}}
        signatures = HARNESS.selected_asset_structure(asset, facts)
        errors = HARNESS.structure_errors(flattened, signatures)
        self.assertTrue(any(".row" in error and ".price-col" in error for error in errors), errors)

    def test_freeze_generates_missing_candidate_assessment(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw)); plan = json.loads(plan_path.read_text())
            del plan["route"]["candidate_assessment"]
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            self.assertEqual(HARNESS.freeze(plan_path), 0)
            frozen = json.loads(plan_path.read_text())
            self.assertEqual(
                [item["layout"] for item in frozen["route"]["candidate_assessment"]],
                frozen["route"]["ranked_candidates"],
            )

    def test_route_rejects_legacy_priority(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw)); plan = json.loads(plan_path.read_text())
            plan["route"]["candidate_assessment"][0]["priority"] = 1
            if len(plan["route"]["candidate_assessment"]) > 1:
                plan["route"]["candidate_assessment"][1]["priority"] = 999
            self.assertTrue(any("priority is retired" in error for error in HARNESS.route_errors(plan)))

    def test_route_rejects_ranked_candidate_order_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw)); plan = json.loads(plan_path.read_text())
            plan["route"]["ranked_candidates"] = list(reversed(plan["route"]["ranked_candidates"]))
            self.assertTrue(any("ranked_candidates is derived" in error for error in HARNESS.route_errors(plan)))

    def test_route_rejects_retired_eligible_layouts(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw)); plan = json.loads(plan_path.read_text())
            plan["route"]["eligible_layouts"] = list(plan["route"]["ranked_candidates"])
            self.assertTrue(any("eligible_layouts is retired" in error for error in HARNESS.route_errors(plan)))

    def test_route_rejects_retired_recommended_layout(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw)); plan = json.loads(plan_path.read_text())
            plan["route"]["recommended_layout"] = plan["route"]["ranked_candidates"][0]
            self.assertTrue(any("recommended_layout is retired" in error for error in HARNESS.route_errors(plan)))

    def test_route_rejects_retired_assessment_status(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw)); plan = json.loads(plan_path.read_text())
            plan["route"]["candidate_assessment"][0]["status"] = "selected"
            self.assertTrue(any("status is retired" in error for error in HARNESS.route_errors(plan)))

    def test_route_accepts_recorded_non_first_override(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw)); plan = json.loads(plan_path.read_text())
            alternate = plan["route"]["ranked_candidates"][1]
            plan["route"]["selection_override"] = {
                "selected_layout": alternate,
                "source": "user-current-turn",
                "reason": "用户选择更强调套餐 block 的承载方式",
                "quote": "使用第二个兼容布局",
            }
            del plan["route"]["selected_layout"]
            plan.pop("selected_asset", None)
            self.assertEqual(HARNESS.route_errors(plan), [])
            self.assertEqual(plan["route"]["selected_layout"], alternate)

    def test_route_rejects_unrecorded_non_first_selection(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw)); plan = json.loads(plan_path.read_text())
            plan["route"]["selected_layout"] = plan["route"]["ranked_candidates"][1]
            self.assertTrue(any("selected_layout is derived" in error for error in HARNESS.route_errors(plan)))

    def test_candidate_reasons_are_source_and_asset_specific(self) -> None:
        assessment = HARNESS.ROUTE.candidate_assessment_v2(FACTS)
        self.assertTrue(all("来源关系为" in item["reason"] for item in assessment))
        self.assertNotIn("structural rank", " ".join(item["reason"] for item in assessment))

    def test_route_rejects_missing_style_variant(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw))
            plan = json.loads(plan_path.read_text())
            del plan["style_variant"]
            self.assertTrue(any("style_variant" in error for error in HARNESS.route_errors(plan)))

    def test_freeze_rejects_html_written_first(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, html = self.make_plan(pathlib.Path(raw)); html.write_text("premature", encoding="utf-8")
            self.assertEqual(HARNESS.freeze(plan_path), 2)

    def test_default_freeze_derives_core_from_selected_asset(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw))
            self.assertEqual(HARNESS.freeze(plan_path), 0)
            frozen_plan = json.loads(plan_path.read_text())
            frozen = frozen_plan["frozen"]
            self.assertEqual(frozen["core_classes_source"], "selected-asset-role-roots")
            self.assertNotIn("recommended_layout", frozen_plan["route"])

    def test_validate_rejects_asset_source_only_with_custom_css(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw); plan_path, html = self.make_plan(root)
            self.assertEqual(HARNESS.freeze(plan_path), 0)
            plan = json.loads(plan_path.read_text()); asset = plan["selected_asset"]
            html.write_text(
                f'<section class="package-section"><!-- ASSET-SOURCE: {asset} -->'
                '<div data-package-group="g1"><div data-package-role="price-room"></div>'
                '<div data-package-role="benefits"></div><div data-package-role="rules"></div></div></section>',
                encoding="utf-8",
            )
            self.assertEqual(HARNESS.validate(plan_path, html, None), 2)

    def test_source_copy_gate_rejects_invented_room_summary(self) -> None:
        source = "房型：5号山中、1号旧林、10号晴原、8号知竹、2号故渊、6号松津"
        html = '<section class="package-section"><h3>空山隐·六房型任选</h3><span>[住]</span><div>5号山中</div></section>'
        with patch.object(HARNESS.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=source)):
            errors = HARNESS.source_copy_errors(html, pathlib.Path("fixture.pdf"))
        self.assertTrue(any("空山隐·六房型任选" in error for error in errors))

    def test_source_copy_gate_accepts_verbatim_rooms_and_structural_tag(self) -> None:
        source = "房型：5号山中、1号旧林"
        html = '<section class="package-section"><span>[住]</span><div>5号山中</div><div>1号旧林</div></section>'
        with patch.object(HARNESS.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=source)):
            self.assertEqual(HARNESS.source_copy_errors(html, pathlib.Path("fixture.pdf")), [])

    def test_missing_source_rule_is_rejected(self) -> None:
        html = '<section><div data-package-role="price-room">测试大床房</div></section>'
        errors = HARNESS.source_completeness_errors(html, FACTS)
        self.assertTrue(any("有效期内使用" in error for error in errors), errors)

    def test_schema_style_override_fields_are_accepted_by_harness(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            plan_path, _ = self.make_plan(pathlib.Path(raw))
            plan = json.loads(plan_path.read_text())
            plan["property_overrides"] = [{
                "selector": ".card", "property": "height", "reason": "user requested",
                "source": "user-current-turn", "quote": "把卡片加高",
            }]
            self.assertEqual(HARNESS.route_errors(plan), [])

    def test_independent_pdf_validator_is_connected(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw); plan_path, html = self.make_plan(root)
            html.write_text("<section></section>", encoding="utf-8")
            invoked = []
            def fake_run(args, **kwargs):
                invoked.append(args)
                report = pathlib.Path(args[args.index("--report") + 1])
                report.write_text(json.dumps({"status": "passed", "errors": []}), encoding="utf-8")
                return SimpleNamespace(returncode=0, stdout="")
            with patch.object(HARNESS.subprocess, "run", side_effect=fake_run):
                self.assertEqual(HARNESS.independent_route_errors(plan_path, html), [])
            self.assertTrue(any(str(HARNESS.ROUTE_VALIDATOR) in command for command in invoked), invoked)


if __name__ == "__main__": unittest.main()
