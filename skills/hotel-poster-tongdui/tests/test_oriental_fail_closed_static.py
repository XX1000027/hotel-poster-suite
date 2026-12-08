#!/usr/bin/env python3
import importlib.util
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path("/__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py")
SPEC = importlib.util.spec_from_file_location("poster_module_validator", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class OrientalStaticGateTest(unittest.TestCase):
    def package_errors(self, html):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "index.html"
            path.write_text(html, encoding="utf-8")
            return MODULE.validate_package(path, html)

    def test_non_n_package_without_semantic_icon_fails(self):
        html = '<main data-style-variant="oriental"><div class="benefit__tag">食</div></main>'
        errors = self.package_errors(html)
        self.assertTrue(any("缺少同一 tag 内的语义图标" in error for error in errors), errors)
        self.assertTrue(any('data-benefit-icon="food"' in error for error in errors), errors)

    def test_non_n_package_with_semantic_icon_passes_new_gate(self):
        html = '<main data-style-variant="oriental"><div class="benefit__tag">食<i data-benefit-icon="food"></i></div></main>'
        errors = self.package_errors(html)
        self.assertFalse(any("缺少同一 tag 内的语义图标" in error for error in errors), errors)
        self.assertFalse(any('data-benefit-icon="food"' in error for error in errors), errors)

    def test_unconverted_oriental_zone1_heading_fails(self):
        html = '<main data-style-variant="oriental"><header class="exchange-heading"><h3>门店</h3></header></main>'
        errors = MODULE.validate_zone1(Path("/tmp/index.html"), html)
        self.assertTrue(any("每个 Zone1 分组" in error for error in errors), errors)

    def test_marked_oriental_zone1_heading_passes_new_gate(self):
        html = '<main data-style-variant="oriental"><header class="exchange-heading" data-oriental-zone1="true"><h3>门店</h3></header></main>'
        errors = MODULE.validate_zone1(Path("/tmp/index.html"), html)
        self.assertFalse(any("每个 Zone1 分组" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
