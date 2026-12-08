import importlib.util
import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('wild_route', ROOT / 'scripts/package_route_model.py')
route = importlib.util.module_from_spec(spec)
spec.loader.exec_module(route)


class WildLuxuryRoutingTest(unittest.TestCase):
    def test_existing_styles_unchanged(self):
        self.assertEqual(route.family_registry_errors(), [])
        self.assertIsNone(route.registered_family_asset('A', 'default'))
        self.assertEqual(route.registered_family_asset('A', 'oriental').name, 'package-A-oriental.html')

    def test_reference_not_treated_as_approved_family(self):
        # A/B are now registered. An existing reference file alone must still
        # not authorize a family absent from the registry.
        with tempfile.TemporaryDirectory() as raw:
            registry = pathlib.Path(raw) / 'registry.json'
            registry.write_text(json.dumps({'styleVariants': {'wild-luxury': {'approvedFamilyAssets': {}}}}))
            with patch.object(route, 'FAMILY_REGISTRY', registry), patch.object(route, 'family_registry_errors', return_value=[]):
                for layout in ['A', 'B']:
                    with self.assertRaisesRegex(ValueError, 'no registered complete family'):
                        route.registered_family_asset(layout, 'wild-luxury')

    def test_registered_a_b_families_resolve(self):
        for layout in ['A', 'B']:
            asset = route.registered_family_asset(layout, 'wild-luxury')
            self.assertEqual(asset.name, f'package-{layout}-wild-luxury.html')
            self.assertTrue(asset.is_file())

    def test_confirmed_store_header_is_complete_family(self):
        asset = route.registered_family_asset('H-STORE-HEADER', 'wild-luxury')
        self.assertEqual(asset.name, 'package-H-store-header-wild-luxury.html')
        html = asset.read_text()
        for role in ['price-room', 'benefits', 'rules']:
            self.assertIn('data-package-role="' + role + '"', html)
        self.assertIn('data-layout="H-STORE-HEADER"', html)

    def test_registered_wild_family_resolution_and_missing_file(self):
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            assets = root / 'assets'
            (assets / 'wild-luxury').mkdir(parents=True)
            registry = root / 'registry.json'
            registry.write_text(json.dumps({'styleVariants': {'wild-luxury': {'approvedFamilyAssets': {'A': 'wild-luxury/package-A.html'}}}}))
            asset = assets / 'wild-luxury/package-A.html'
            asset.write_text('<section data-package-role="price-room"></section>')
            with patch.object(route, 'ROOT', root), patch.object(route, 'FAMILY_REGISTRY', registry), patch.object(route, 'family_registry_errors', return_value=[]):
                self.assertEqual(route.registered_family_asset('A', 'wild-luxury'), asset.resolve())
                asset.unlink()
                with self.assertRaisesRegex(ValueError, 'is missing'):
                    route.registered_family_asset('A', 'wild-luxury')

    def test_unknown_style_rejected(self):
        with self.assertRaisesRegex(ValueError, 'unknown package style'):
            route.registered_family_asset('A', 'nonexistent')


if __name__ == '__main__':
    unittest.main()
