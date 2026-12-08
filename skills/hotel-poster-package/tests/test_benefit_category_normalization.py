#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
VALIDATOR_PATH = ROOT / "scripts/validate_package_html.py"
SPEC = importlib.util.spec_from_file_location("package_benefit_category_validator", VALIDATOR_PATH)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


class BenefitCategoryNormalizationTest(unittest.TestCase):
    def test_distributed_alias_categories_are_rejected(self) -> None:
        html = """
        <div class="benefits">
          <div class="benefit"><span class="benefit__tag">[游]</span><div>徒步体验</div></div>
          <div class="benefit"><span class="benefit__tag">[享]</span><div>免费停车</div></div>
        </div>
        """
        errors = VALIDATOR.validate_benefit_category_normalization(html)
        self.assertTrue(any("必须归并到 `享`" in error for error in errors))

    def test_source_aliases_may_be_recorded_after_visible_merge(self) -> None:
        html = """
        <div class="benefits">
          <div class="benefit">
            <span class="benefit__tag" data-benefit-source-tag="游,赠,享">[享]</span>
            <div>徒步体验</div><div>伴手礼</div><div>免费停车</div>
          </div>
        </div>
        """
        self.assertEqual(VALIDATOR.validate_benefit_category_normalization(html), [])

    def test_duplicate_canonical_category_in_one_scope_is_rejected(self) -> None:
        html = """
        <div data-package-scope="shared">
          <div data-package-role="benefits">
            <div class="benefit"><span class="benefit__tag">食</span><div>早餐</div></div>
            <div class="benefit"><span class="benefit__tag">食</span><div>下午茶</div></div>
          </div>
        </div>
        """
        errors = VALIDATOR.validate_benefit_category_normalization(html)
        self.assertTrue(any("重复的 `食` carrier" in error for error in errors))

    def test_same_category_in_distinct_scopes_is_allowed(self) -> None:
        html = """
        <div data-package-scope="price-p1"><div data-package-role="benefits">
          <div class="benefit"><span class="benefit__tag">食</span><div>早餐</div></div>
        </div></div>
        <div data-package-scope="price-p2"><div data-package-role="benefits">
          <div class="benefit"><span class="benefit__tag">食</span><div>晚餐</div></div>
        </div></div>
        """
        self.assertEqual(VALIDATOR.validate_benefit_category_normalization(html), [])


if __name__ == "__main__":
    unittest.main()
