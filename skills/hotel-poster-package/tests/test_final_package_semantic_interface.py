#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import pathlib
import unittest


VALIDATOR = pathlib.Path(__file__).parents[1] / "scripts" / "validate_package_html.py"
RENDER_VALIDATOR = pathlib.Path(__file__).parents[2] / "hotel-poster-full-poster" / "scripts" / "poster_render_validator.py"
SPEC = importlib.util.spec_from_file_location("package_html_validator", VALIDATOR)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


VALID = """
<section class="package-section">
  <div data-package-group="package-01" data-benefits-state="present" data-rules-state="present">
    <div data-package-role="price-room">1晚999元起｜大床房</div>
    <div data-package-role="benefits">双人早餐</div>
    <div data-package-role="rules">有效期内使用</div>
  </div>
</section>
"""


class FinalPackageSemanticInterfaceTest(unittest.TestCase):
    def test_complete_interface_passes(self) -> None:
        self.assertEqual(MODULE.validate_final_package_semantics(VALID), [])

    def test_missing_group_fails(self) -> None:
        broken = VALID.replace(' data-package-group="package-01"', "")
        self.assertTrue(MODULE.validate_final_package_semantics(broken))

    def test_each_missing_role_fails(self) -> None:
        for role in ("price-room", "benefits", "rules"):
            with self.subTest(role=role):
                broken = VALID.replace(f'data-package-role="{role}"', f'data-package-role-removed="{role}"')
                errors = MODULE.validate_final_package_semantics(broken)
                self.assertTrue(any(role in error for error in errors), errors)

    def test_role_outside_group_fails(self) -> None:
        broken = VALID.replace(
            '<div data-package-role="benefits">双人早餐</div>',
            '</div><div data-package-role="benefits">双人早餐</div><div data-package-group="package-01-extra">',
        )
        self.assertTrue(MODULE.validate_final_package_semantics(broken))

    def test_duplicate_group_fails(self) -> None:
        broken = VALID + VALID
        self.assertTrue(any("必须唯一" in error for error in MODULE.validate_final_package_semantics(broken)))

    def test_explicit_none_may_omit_visible_roles(self) -> None:
        html = """
        <section class="package-section">
          <div data-package-group="package-none" data-benefits-state="explicit-none" data-rules-state="explicit-none">
            <div data-package-role="price-room">1晚999元起｜大床房</div>
          </div>
        </section>
        """
        self.assertEqual(MODULE.validate_final_package_semantics(html), [])

    def test_render_gate_requires_only_present_optional_roles(self) -> None:
        source = RENDER_VALIDATOR.read_text(encoding="utf-8")
        self.assertIn("if (root.dataset.benefitsState === 'present') requiredRoles.add('benefits');", source)
        self.assertIn("if (root.dataset.rulesState === 'present') requiredRoles.add('rules');", source)
        self.assertNotIn("const missingRoles = [...allowedRoles].filter", source)

    def test_missing_state_is_unresolved_and_fails(self) -> None:
        broken = VALID.replace(' data-benefits-state="present"', "")
        errors = MODULE.validate_final_package_semantics(broken)
        self.assertTrue(any("unresolved" in error for error in errors), errors)

    def test_store_is_an_entity_inside_price_room_not_a_fourth_role(self) -> None:
        store_html = VALID.replace(
            "1晚999元起｜大床房",
            '<div data-package-entity="store">丽江古城店</div><div data-package-entity="room">大床房</div><div>1晚999元起</div>',
        )
        self.assertEqual(MODULE.validate_final_package_semantics(store_html), [])

    def test_store_cannot_replace_price_room_role(self) -> None:
        broken = VALID.replace(
            'data-package-role="price-room"',
            'data-package-entity="store"',
        )
        errors = MODULE.validate_final_package_semantics(broken)
        self.assertTrue(any("price-room" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
