import importlib.util
from pathlib import Path
import unittest


VALIDATOR = Path("/__HOTEL_POSTER_SUITE__/agent") / "hooks/poster-module-validator.py"
SPEC = importlib.util.spec_from_file_location("poster_module_validator", VALIDATOR)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)


class HeroModuleValidatorTests(unittest.TestCase):
    def setUp(self):
        self.asset = Path(__file__).parents[1] / "assets/hero-A-yuemushan.html"
        self.html = MODULE.read_html(self.asset)

    def test_canonical_hero_asset_passes(self):
        self.assertEqual(MODULE.validate_hero(self.asset, self.html), [])

    def test_pure_black_is_rejected(self):
        broken = self.html.replace("#1a1410", "#000", 1)
        errors = MODULE.validate_hero(self.asset, broken)
        self.assertTrue(any("纯黑" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
