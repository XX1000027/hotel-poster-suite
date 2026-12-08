#!/usr/bin/env python3
import importlib.util
import json
from pathlib import Path
import unittest


SCRIPT = Path(__file__).parents[1] / "scripts" / "tongdui_asset_harness.py"
SPEC = importlib.util.spec_from_file_location("tongdui_asset_harness", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


PACKAGE_ASSET = "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/package-N-dense-exchange-split.html"
PACKAGE_REGISTRY = "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/layout-registry.json"
ZONE1_ASSET = "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-zone1-narrative/assets/zone1-overlap-section.html"
DEFAULT_FONT = Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-tongdui/assets/tongdui-header/HYRuiYiSong.ttf")


def valid_plan():
    return {
        "version": 1,
        "source_wireframe": "/tmp/source.pdf",
        "image_package": "/tmp/image-package.json",
        "content_contract": "/tmp/content-contract.json",
        "hero_prompt_contract": {
            "file": "/tmp/brand-hero-prompt.md",
            "contract_file": "/tmp/brand-hero-prompt-contract.json",
            "validation_report": "/tmp/brand-hero-prompt-validation.json",
        },
        "modules": [
            {"id": "package-main", "asset": PACKAGE_ASSET, "package_group": "shared-offer"},
            {"id": "zone1-a", "section_id": "section-a", "asset": ZONE1_ASSET},
        ],
    }


def valid_manifest():
    return {
        "version": "1.1",
        "source": {"wireframe": "/tmp/source.pdf", "image_packages": []},
        "asset_plan": "/tmp/asset-plan.json",
        "image_package": "/tmp/image-package.json",
        "content_contract": "/tmp/content-contract.json",
        "hero_prompt": {
            "prompt": "/tmp/brand-hero-prompt.md",
            "contract": "/tmp/brand-hero-prompt-contract.json",
            "report": "/tmp/brand-hero-prompt-validation.json",
        },
        "visual_theme": {
            "id": "default",
            "module_title": "full-poster-default",
            "rooms_header": "rooms-default",
            "package_header": "package-asset-default",
            "notice": "notice-default",
            "font_asset": str(DEFAULT_FONT),
            "font_sha256": MODULE.file_sha256(DEFAULT_FONT),
        },
        "package": {"asset": PACKAGE_ASSET, "routing_authority": "hotel-poster-package", "candidate_source": PACKAGE_REGISTRY, "skus": [{
            "id": "sku-1", "price_tiers": ["1晚499元"], "inventory_refs": ["hotel-a"],
            "benefit_scope": "sku", "benefit_items": ["双人早餐"], "rule_items": ["周末加价100元"]
        }]},
        "zone1_sections": [{"module_id": "zone1-a", "section_id": "section-a", "kind": "narrative", "exchange_group": "group-a"}],
        "exchange_groups": [{"id": "group-a", "properties": [{"id": "hotel-a"}]}],
        "render_order": ["hero", "package", "notice"],
        "module_routes": [
            {"module": "package", "asset": PACKAGE_ASSET},
            {"module": "zone1", "asset": ZONE1_ASSET},
        ],
    }


class TongduiHarnessContractTest(unittest.TestCase):
    def test_valid_contract(self):
        self.assertEqual(MODULE.preflight_errors(valid_manifest(), valid_plan(), Path("/tmp/asset-plan.json")), [])

    def test_zone1_section_binding_is_required(self):
        plan = valid_plan()
        plan["modules"][1].pop("section_id")
        errors = MODULE.preflight_errors(valid_manifest(), plan, Path("/tmp/asset-plan.json"))
        self.assertTrue(any("zone1_sections must exactly match" in error for error in errors), errors)

    def test_visual_support_kind_is_allowed_but_unknown_kind_fails(self):
        manifest = valid_manifest()
        manifest["zone1_sections"][0]["kind"] = "visual-support"
        self.assertEqual(MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json")), [])
        manifest["zone1_sections"][0]["kind"] = "support"
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertTrue(any("kind must be narrative or visual-support" in error for error in errors), errors)

    def test_standalone_shared_asset_is_blocked(self):
        manifest = valid_manifest()
        plan = valid_plan()
        bad = "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/package-shared-benefits-rules.html"
        manifest["package"]["asset"] = bad
        plan["modules"][0]["asset"] = bad
        errors = MODULE.preflight_errors(manifest, plan, Path("/tmp/asset-plan.json"))
        self.assertTrue(any("standalone" in error for error in errors))

    def test_adapter_layout_allowlist_is_blocked(self):
        manifest = valid_manifest()
        manifest["package"]["adapter_layout_allowlist"] = ["H", "I", "K", "N"]
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertTrue(any("adapter_layout_allowlist" in error for error in errors), errors)

    def test_package_routing_authority_is_atomic_skill(self):
        manifest = valid_manifest()
        manifest["package"]["routing_authority"] = "hotel-poster-tongdui"
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertTrue(any("routing_authority" in error for error in errors), errors)

    def test_single_inventory_multi_price_shared_group_prefers_a_over_h(self):
        manifest = valid_manifest()
        sku = manifest["package"]["skus"][0]
        sku.update({
            "price_tiers": ["1晚499元", "2晚798元"],
            "benefit_scope": "shared",
            "rules_scope": "shared",
        })
        plan = valid_plan()
        plan["modules"][0].update({
            "package_family": {"layout": "H"},
            "package_route": {
                "selected_layout": "H",
                "eligible_layouts": ["A", "H"],
                "candidate_assessment": {
                    "A": {"status": "rejected", "priority": 2},
                    "H": {"status": "selected", "priority": 1},
                },
            },
        })
        errors = MODULE.preflight_errors(manifest, plan, Path("/tmp/asset-plan.json"))
        self.assertTrue(any("prefers A" in error for error in errors), errors)

    def test_multi_tier_with_one_multi_price_shared_group_prefers_e(self):
        manifest = valid_manifest()
        first = manifest["package"]["skus"][0]
        first.update({"benefit_scope": "shared", "rules_scope": "shared"})
        second = dict(first)
        second.update({
            "id": "sku-2",
            "source_sku_ids": ["raw-2"],
            "inventory_refs": ["hotel-b"],
            "price_tiers": ["1晚588元", "2晚788元"],
        })
        manifest["package"]["skus"].append(second)
        manifest["exchange_groups"][0]["properties"].append({"id": "hotel-b"})
        plan = valid_plan()
        plan["modules"][0].update({
            "package_family": {"layout": "E"},
            "package_route": {
                "selected_layout": "E",
                "eligible_layouts": ["E", "H"],
                "candidate_assessment": {
                    "E": {"status": "selected", "priority": 1},
                    "H": {"status": "rejected", "priority": 2},
                },
            },
        })
        errors = MODULE.preflight_errors(manifest, plan, Path("/tmp/asset-plan.json"))
        self.assertFalse(any("deterministic package routing" in error for error in errors), errors)

    def test_h_remains_available_for_ambiguous_non_shared_structure(self):
        manifest = valid_manifest()
        plan = valid_plan()
        plan["modules"][0].update({
            "package_family": {"layout": "H"},
            "package_route": {"selected_layout": "H"},
        })
        errors = MODULE.preflight_errors(manifest, plan, Path("/tmp/asset-plan.json"))
        self.assertFalse(any("deterministic package routing" in error for error in errors), errors)

    def test_invented_exchange_labels_require_contract_provenance(self):
        html = '<p>EXCHANGE PROPERTY 01</p><p>门店信息 02</p>'
        self.assertEqual(MODULE.invented_exchange_labels(html, {}), ["EXCHANGE PROPERTY 01", "门店信息 02"])
        contract = {"allowed": ["EXCHANGE PROPERTY 01", "门店信息 02"]}
        self.assertEqual(MODULE.invented_exchange_labels(html, contract), [])

    def test_cross_package_benefit_asset_is_blocked(self):
        plan = valid_plan()
        plan["modules"].append({
            "id": "package-benefits",
            "asset": "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/package-J-compact-price.html",
            "package_group": "shared-offer",
        })
        errors = MODULE.preflight_errors(valid_manifest(), plan, Path("/tmp/asset-plan.json"))
        self.assertTrue(any("price/benefits/rules" in error for error in errors))

    def test_missing_hero_contract_is_blocked(self):
        manifest = valid_manifest()
        manifest.pop("hero_prompt")
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertTrue(any("hero_prompt" in error for error in errors))

    def test_full_poster_contract_bindings_are_fail_closed(self):
        cases = (
            ("source_wireframe", "/tmp/other.pdf", "source_wireframe"),
            ("image_package", "/tmp/other-images.json", "image_package"),
            ("content_contract", "/tmp/other-content.json", "content_contract"),
        )
        for key, value, expected in cases:
            with self.subTest(key=key):
                plan = valid_plan()
                plan[key] = value
                errors = MODULE.preflight_errors(valid_manifest(), plan, Path("/tmp/asset-plan.json"))
                self.assertTrue(any(expected in error for error in errors), errors)

    def test_routing_hash_covers_full_poster_bindings(self):
        manifest = valid_manifest()
        original = MODULE.canonical_hash(MODULE.routing_contract(manifest))
        for key in ("image_package", "content_contract"):
            changed = valid_manifest()
            changed[key] = f"/tmp/changed-{key}.json"
            self.assertNotEqual(original, MODULE.canonical_hash(MODULE.routing_contract(changed)))

    def test_visual_theme_is_required_and_frozen(self):
        manifest = valid_manifest()
        manifest.pop("visual_theme")
        self.assertTrue(any("visual_theme" in e for e in MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))))
        original = MODULE.canonical_hash(MODULE.routing_contract(valid_manifest()))
        changed = valid_manifest()
        changed["visual_theme"] = {
            "id": "oriental", "module_title": "full-poster-oriental",
            "rooms_header": "rooms-oriental", "package_header": "package-oriental-component",
            "notice": "notice-oriental",
            "font_asset": "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/assets/SourceHanSerifSC-VF.otf",
            "font_sha256": MODULE.file_sha256(Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/assets/SourceHanSerifSC-VF.otf")),
        }
        self.assertNotEqual(original, MODULE.canonical_hash(MODULE.routing_contract(changed)))

    def test_mixed_theme_profile_is_blocked(self):
        manifest = valid_manifest()
        manifest["visual_theme"]["rooms_header"] = "rooms-oriental"
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertTrue(any("rooms_header" in e for e in errors))

    def test_source_sku_merge_requires_basis(self):
        manifest = valid_manifest()
        manifest["package"]["skus"][0]["source_sku_ids"] = ["raw-1", "raw-2"]
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertTrue(any("merge_basis" in e for e in errors))

    def test_identical_merge_requires_matching_source_snapshots(self):
        manifest = valid_manifest()
        sku = manifest["package"]["skus"][0]
        sku.update({
            "source_sku_ids": ["raw-1", "raw-2"],
            "merge_basis": "same_inventory_same_benefits_same_rules",
            "source_skus": [
                {"id": "raw-1", "inventory_refs": ["hotel-a"], "benefit_items": ["双人早餐"], "rule_items": ["周末加价100元"]},
                {"id": "raw-2", "inventory_refs": ["hotel-a"], "benefit_items": ["不同权益"], "rule_items": ["周末加价100元"]},
            ],
        })
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertTrue(any("not identical" in e for e in errors), errors)

    def test_identical_non_price_skus_must_merge_for_display(self):
        manifest = valid_manifest()
        first = manifest["package"]["skus"][0]
        second = dict(first)
        second.update({
            "id": "sku-2",
            "source_sku_ids": ["raw-2"],
            "price_tiers": ["2晚798元"],
        })
        manifest["package"]["skus"].append(second)
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertTrue(any("identical non-price display content" in e for e in errors), errors)

    def test_different_benefits_keep_separate_display_skus(self):
        manifest = valid_manifest()
        first = manifest["package"]["skus"][0]
        second = dict(first)
        second.update({
            "id": "sku-2",
            "source_sku_ids": ["raw-2"],
            "price_tiers": ["2晚798元"],
            "benefit_items": ["双人早餐", "独立下午茶"],
        })
        manifest["package"]["skus"].append(second)
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertFalse(any("identical non-price display content" in e for e in errors), errors)

    def test_explicit_merge_requires_source_evidence(self):
        manifest = valid_manifest()
        sku = manifest["package"]["skus"][0]
        sku.update({"source_sku_ids": ["raw-1", "raw-2"], "merge_basis": "source_explicit_group"})
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertTrue(any("merge_evidence" in e for e in errors), errors)

    def test_sku_content_arrays_are_required(self):
        manifest = valid_manifest()
        manifest["package"]["skus"][0].pop("benefit_items")
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertTrue(any("benefit_items" in e for e in errors), errors)

    def test_unknown_inventory_ref_is_blocked(self):
        manifest = valid_manifest()
        manifest["package"]["skus"][0]["inventory_refs"] = ["missing-store"]
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertTrue(any("unknown inventory_refs" in e for e in errors))

    def test_shared_scope_requires_identical_group_content(self):
        manifest = valid_manifest()
        first = manifest["package"]["skus"][0]
        first.update({"benefit_scope": "shared", "rules_scope": "shared"})
        second = dict(first)
        second.update({"id": "sku-2", "benefit_items": ["不同权益"]})
        manifest["package"]["skus"].append(second)
        errors = MODULE.preflight_errors(manifest, valid_plan(), Path("/tmp/asset-plan.json"))
        self.assertTrue(any("shared benefit_items must be identical" in e for e in errors), errors)

    def test_harness_wires_tongdui_render_validator(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn('"validator": "tongdui-render"', source)
        self.assertIn("TONGDUI_RENDER_VALIDATOR", source)
        self.assertIn("tongdui computed-layout validator failed", source)

    def test_render_validator_locks_font_loading_price_title_and_layout_n_gap(self):
        source = (SCRIPT.parents[0] / "tongdui_render_validator.py").read_text(encoding="utf-8")
        self.assertIn("document.fonts.check", source)
        self.assertIn("TD-PACKAGE-PRICE-TITLE-FONT-015", source)
        self.assertIn("TD-SKU-CONTENT-016", source)
        self.assertIn("TD-SHARED-PACKAGE-018", source)
        self.assertIn('data-package-scope="shared"', source)
        self.assertIn(".pkg-dense-section,[data-package-group]", source)

    def test_oriental_visual_fail_closed_rules_are_wired(self):
        source = (SCRIPT.parents[0] / "tongdui_render_validator.py").read_text(encoding="utf-8")
        contract = json.loads((SCRIPT.parents[1] / "references" / "tongdui-render-contract.json").read_text(encoding="utf-8"))
        rule_ids = {rule["id"] for rule in contract["oriental_fail_closed_rules"]}
        expected = {
            "TD-ORIENTAL-ROOM-ALIGN-019",
            "TD-ORIENTAL-ZONE1-COVERAGE-020",
            "TD-ORIENTAL-BENEFIT-ICON-021",
            "TD-ZONE1-MODULE-BINDING-024",
            "TD-ZONE1-SECTION-GAP-025",
        }
        self.assertEqual(rule_ids, expected)
        for rule_id in expected:
            self.assertIn(rule_id, source)
        self.assertIn("getBoundingClientRect", source)
        self.assertIn("getComputedStyle", source)
        self.assertIn("[data-benefit-icon]", source)
        harness_source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("Oriental visual gate coverage incomplete", harness_source)
        self.assertIn('render_report.get("evaluated_rules", [])', harness_source)

    def test_canonical_validator_runs_atomic_validators_with_tongdui_profile(self):
        source = SCRIPT.read_text(encoding="utf-8")
        base_call = source[source.index('sys.executable, str(BASE_HARNESS), "validate"'):]
        base_call = base_call[:base_call.index("])\n")]
        self.assertIn("--run-validators", base_call)
        self.assertIn('"--validation-profile", "tongdui"', base_call)


if __name__ == "__main__":
    unittest.main()
