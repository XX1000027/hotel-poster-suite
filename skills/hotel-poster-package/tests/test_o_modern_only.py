import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('package_route_model', ROOT / 'scripts/package_route_model.py')
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)
spec2 = importlib.util.spec_from_file_location('validate_package_html', ROOT / 'scripts/validate_package_html.py')
validator = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(validator)


class ModernOnlyTest(unittest.TestCase):
    def test_only_modern_can_resolve_o(self):
        self.assertEqual(model.registered_family_asset('O', 'modern'), (ROOT/'assets/package-O-room-benefits-table.html').resolve())
        for variant in ('default', 'oriental', 'wild-luxury'):
            with self.assertRaises(ValueError):
                model.registered_family_asset('O', variant)

    def test_static_validation_rejects_nonmodern_o(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'candidate.html'
            path.write_text('<section data-layout="O" data-package-style="oriental"></section>')
            self.assertTrue(any('仅适用于现代风格' in s for s in validator.validate(path)))
            path.write_text('<section data-layout="O" data-package-style="modern"></section>')
            self.assertFalse(any('仅适用于现代风格' in s for s in validator.validate(path)))


if __name__ == '__main__':
    unittest.main()
