#!/usr/bin/env python3
"""Fast, browser-free regressions for shared poster hardening rules."""

from __future__ import annotations

import importlib.util
import pathlib
import unittest


VALIDATOR_PATH = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py")
REGRESSION_CASES = (
    "rooms-oriental-scope-standard-pass",
    "rooms-oriental-scope-dom-fail",
    "benefit-item-gap-pass",
    "benefit-item-gap-fail",
    "zone1-number-prefix-pass",
    "zone1-number-prefix-fail",
    "visible-parentheses-pass",
    "visible-fullwidth-parentheses-fail",
)
SPEC = importlib.util.spec_from_file_location("poster_module_validator", VALIDATOR_PATH)
VALIDATOR = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(VALIDATOR)
PACKAGE_VALIDATOR_PATH = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/scripts/validate_package_html.py")
PACKAGE_SPEC = importlib.util.spec_from_file_location("package_html_validator", PACKAGE_VALIDATOR_PATH)
PACKAGE_VALIDATOR = importlib.util.module_from_spec(PACKAGE_SPEC)
assert PACKAGE_SPEC.loader is not None
PACKAGE_SPEC.loader.exec_module(PACKAGE_VALIDATOR)


class GenericHardeningTests(unittest.TestCase):
    def test_rooms_css_compatibility_selector_is_not_a_style_declaration(self) -> None:
        html = """<style>.poster[data-style-variant='oriental'] .room__name{font-weight:400}</style>
        <main class='poster'><h3 class='room__name'>普通房型</h3></main>"""
        self.assertFalse(VALIDATOR.has_oriental_variant(html))

    def test_rooms_dom_style_declaration_is_oriental(self) -> None:
        html = """<style>.room__name{font-weight:400}</style>
        <main class='poster' data-style-variant='oriental'><h3 class='room__name'>东方房型</h3></main>"""
        self.assertTrue(VALIDATOR.has_oriental_variant(html))

    def test_standard_rooms_asset_passes_standard_font_scope(self) -> None:
        asset = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-rooms/assets/standard/rooms-standard.html")
        violations = VALIDATOR.validate_rooms(asset, asset.read_text(encoding="utf-8"))
        self.assertFalse(any("东方 rooms `.room__name`" in item for item in violations), violations)

    def test_benefit_item_gap_pass_and_fail(self) -> None:
        asset = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/oriental/package-B-oriental.html")
        passing = asset.read_text(encoding="utf-8")
        passing_css = PACKAGE_VALIDATOR.extract_style_blocks(passing)
        self.assertFalse(any("gap:12px" in item for item in PACKAGE_VALIDATOR.validate_oriental_style(passing, passing_css)))
        failing = passing.replace(".oriental-benefit__content{\n      display:flex;\n      flex-direction:column;\n      gap:12px", ".oriental-benefit__content{\n      display:flex;\n      flex-direction:column;\n      gap:8px", 1)
        failing_css = PACKAGE_VALIDATOR.extract_style_blocks(failing)
        self.assertTrue(any("gap:12px" in item for item in PACKAGE_VALIDATOR.validate_oriental_style(failing, failing_css)))

    def test_zone1_number_prefix_pass_and_fail(self) -> None:
        base = '<section data-copy-module="zone1"><p>坐落于古城核心地段</p></section>'
        self.assertFalse(any("线框结构序号" in item for item in VALIDATOR.validate_zone1(pathlib.Path("zone1.html"), base)))
        failing = base.replace("坐落于", "1. 坐落于")
        self.assertTrue(any("线框结构序号" in item for item in VALIDATOR.validate_zone1(pathlib.Path("zone1.html"), failing)))

    def test_visible_parentheses_pass_and_fail(self) -> None:
        passing = '<main data-copy-module="notice"><p>早餐(不含门票)</p></main>'
        failing = passing.replace("(不含门票)", "（不含门票）")
        self.assertFalse(any("半角括号" in item for item in VALIDATOR.validate_full_poster(pathlib.Path("poster.html"), passing)))
        self.assertTrue(any("半角括号" in item for item in VALIDATOR.validate_full_poster(pathlib.Path("poster.html"), failing)))

    def test_aria_hidden_parentheses_pass_and_fail(self) -> None:
        for style in ('default', 'oriental'):
            for module in ('hero', 'package', 'zone1', 'zone2', 'rooms', 'notice'):
                with self.subTest(style=style, module=module):
                    prefix = f'<main data-style-variant="{style}" data-copy-module="{module}">'
                    passing = prefix + '早餐<span aria-hidden="true">(</span>不含门票<span aria-hidden="true">)</span></main>'
                    self.assertEqual(VALIDATOR.validate_visible_parentheses(passing), [])
                    failing = passing.replace('(', '（').replace(')', '）')
                    self.assertTrue(any('半角括号' in e for e in VALIDATOR.validate_visible_parentheses(failing)))
                    self.assertEqual(VALIDATOR.validate_visible_parentheses(prefix + '<span hidden>来源（原文）</span>早餐(双人)</main>'), [])

    def test_visible_entity_parentheses_fail(self) -> None:
        html = '<p><span aria-hidden="true">&#xff08;</span>说明&#xff09;</p>'
        self.assertTrue(any('半角括号' in e for e in VALIDATOR.validate_visible_parentheses(html)))

    def test_split_unpaired_and_duplicate_parentheses_fail(self) -> None:
        for html in ('<p><span>(</span>说明</p>', '<p>)说明(</p>', '<p><span>(</span><span>(</span>说明))</p>'):
            with self.subTest(html=html):
                self.assertTrue(VALIDATOR.validate_visible_parentheses(html))


if __name__ == "__main__":
    unittest.main()
