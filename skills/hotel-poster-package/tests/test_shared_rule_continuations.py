#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
VALIDATOR_PATH = ROOT / "scripts/validate_package_html.py"
SPEC = importlib.util.spec_from_file_location("package_shared_rule_validator", VALIDATOR_PATH)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


class SharedRuleContinuationTest(unittest.TestCase):
    CSS = ".shared-rules{display:flex}.shared-rule{display:flex;gap:8px}.shared-rule__key{flex:0 0 auto}"

    def test_continuation_inside_value_is_allowed(self) -> None:
        html = """
        <div class="shared-rule"><span class="shared-rule__key">加价规则：</span>
          <span class="shared-rule__value"><span>平日不加价！</span><span>国庆补差价500元</span></span>
        </div>
        """
        self.assertEqual(VALIDATOR.validate_shared_rules(html, self.CSS), [])

    def test_empty_key_continuation_row_is_rejected(self) -> None:
        html = """
        <div class="shared-rule"><span class="shared-rule__key">加价规则：</span><span class="shared-rule__value">平日不加价！</span></div>
        <div class="shared-rule"><span class="shared-rule__key"></span><span class="shared-rule__value">国庆补差价500元</span></div>
        """
        errors = VALIDATOR.validate_shared_rules(html, self.CSS)
        self.assertTrue(any("不能使用空标题" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
