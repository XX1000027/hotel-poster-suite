#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
HARNESS_PATH = ROOT / "scripts/package_demo_harness.py"
SPEC = importlib.util.spec_from_file_location("package_default_asset_semantics", HARNESS_PATH)
assert SPEC and SPEC.loader
HARNESS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HARNESS)

PRESENT_FACTS = {
    "benefits": {"scope": "shared_all"},
    "rules": {"scope": "shared_all"},
}


class DefaultAssetSemanticsTest(unittest.TestCase):
    def test_manual_layout_core_class_registry_is_removed(self) -> None:
        self.assertFalse(hasattr(HARNESS, "CORE_CLASSES"))

    def test_complete_default_assets_derive_core_from_themselves(self) -> None:
        complete = {"A", "B", "C", "D", "E", "F", "G", "H", "H-STORE-HEADER", "I-DESTINATION", "J", "L", "M", "N"}
        for layout in sorted(complete):
            asset = HARNESS.ASSETS / HARNESS.LAYOUT_ASSETS[layout]
            with self.subTest(layout=layout):
                core, source = HARNESS.selected_asset_core_classes(
                    asset.read_text(encoding="utf-8"), layout, "default", PRESENT_FACTS
                )
                self.assertEqual(source, "selected-asset-role-roots")
                self.assertTrue(core)

    def test_incomplete_default_assets_fail_when_missing_present_roles(self) -> None:
        expected_missing = {"I": "benefits", "K": "rules"}
        for layout, missing_role in expected_missing.items():
            asset = HARNESS.ASSETS / HARNESS.LAYOUT_ASSETS[layout]
            with self.subTest(layout=layout):
                with self.assertRaisesRegex(ValueError, missing_role):
                    HARNESS.selected_asset_core_classes(
                        asset.read_text(encoding="utf-8"), layout, "default", PRESENT_FACTS
                    )

    def test_store_header_family_self_declares_complete_roles(self) -> None:
        asset = HARNESS.ASSETS / "package-H-store-header.html"
        core, source = HARNESS.selected_asset_core_classes(
            asset.read_text(encoding="utf-8"), "H-STORE-HEADER", "default", PRESENT_FACTS
        )
        self.assertEqual(source, "selected-asset-role-roots")
        self.assertIn("pkg-card", core)
        self.assertIn("pkg-benefits", core)
        self.assertIn("rules", core)


if __name__ == "__main__":
    unittest.main()
