#!/usr/bin/env python3
from __future__ import annotations

import json
import importlib.util
import pathlib
import unittest


class OrientalRegistryManifestTest(unittest.TestCase):
    def test_oriental_registry_matches_verified_manifest_exactly(self) -> None:
        skill_root = pathlib.Path(__file__).resolve().parents[1]
        registry = json.loads((skill_root / "assets/layout-registry.json").read_text(encoding="utf-8"))
        manifest = json.loads((skill_root / "assets/oriental/manifest.json").read_text(encoding="utf-8"))
        registered = registry["styleVariants"]["oriental"]["approvedFamilyAssets"]
        verified = {
            layout: f"oriental/{filename}"
            for layout, filename in manifest["verified_variants"].items()
        }
        self.assertEqual(registered, verified)
        for relative_path in registered.values():
            with self.subTest(asset=relative_path):
                self.assertTrue((skill_root / "assets" / relative_path).is_file())

    def test_route_model_resolves_every_registered_family(self) -> None:
        skill_root = pathlib.Path(__file__).resolve().parents[1]
        model_path = skill_root / "scripts/package_route_model.py"
        spec = importlib.util.spec_from_file_location("package_route_model_registry_test", model_path)
        assert spec and spec.loader
        model = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(model)
        self.assertEqual(model.family_registry_errors(), [])
        for layout in ("A", "B", "E", "L", "N"):
            with self.subTest(layout=layout):
                self.assertEqual(
                    model.registered_family_asset(layout, "oriental"),
                    (skill_root / f"assets/oriental/package-{layout}-oriental.html").resolve(),
                )
        with self.assertRaisesRegex(ValueError, "create, validate, and register"):
            model.registered_family_asset("F", "oriental")

    def test_unregistered_oriental_layout_requires_new_full_asset(self) -> None:
        skill_root = pathlib.Path(__file__).resolve().parents[1]
        model_path = skill_root / "scripts/package_route_model.py"
        spec = importlib.util.spec_from_file_location("package_route_model_unregistered_test", model_path)
        assert spec and spec.loader
        model = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(model)
        with self.assertRaisesRegex(ValueError, "no registered complete family asset"):
            model.registered_family_asset("M", "oriental")

    def test_every_registered_oriental_asset_self_declares_three_role_roots(self) -> None:
        skill_root = pathlib.Path(__file__).resolve().parents[1]
        for layout in ("A", "B", "E", "L", "N"):
            html = (skill_root / f"assets/oriental/package-{layout}-oriental.html").read_text(encoding="utf-8")
            with self.subTest(layout=layout):
                for role in ("price-room", "benefits", "rules"):
                    self.assertIn(f'data-package-role="{role}"', html)


if __name__ == "__main__":
    unittest.main()
