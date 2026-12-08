#!/usr/bin/env python3
"""Benefit spacing rules must not infer Layout B from `.combined-block`."""

from __future__ import annotations

import importlib.util
import pathlib
import unittest


ROOT = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package")
VALIDATOR_PATH = ROOT / "scripts/validate_package_html.py"
SPEC = importlib.util.spec_from_file_location("validate_package_html", VALIDATOR_PATH)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


def spacing_errors(html: str) -> list[str]:
    return VALIDATOR.validate_benefit_tag_spacing(html, VALIDATOR.extract_style_blocks(html))


class BenefitSpacingLayoutScopeTests(unittest.TestCase):
    def test_title_name_does_not_activate_shared_row(self) -> None:
        self.assertEqual(spacing_errors('<style>.shared-benefits-title{margin:0}</style><h3 class="shared-benefits-title">共享权益</h3>'), [])

    def test_exact_shared_row_still_requires_spacing(self) -> None:
        self.assertTrue(spacing_errors('<style>.shared-benefit{gap:8px}</style><div class="shared-benefit">权益</div>'))
        self.assertEqual(spacing_errors('<style>.shared-benefit{gap:12px}</style><div class="shared-benefit">权益</div>'), [])

    def test_layout_h_store_header_uses_its_own_12px_asset_spacing(self) -> None:
        html = (ROOT / "assets/package-H-store-header.html").read_text(encoding="utf-8")
        self.assertEqual(spacing_errors(html), [])

    def test_layout_b_keeps_20px_spacing(self) -> None:
        html = (ROOT / "assets/package-B-qiuye.html").read_text(encoding="utf-8")
        self.assertEqual(spacing_errors(html), [])

        wrong = html.replace("gap:20px;", "gap:12px;", 1)
        self.assertTrue(any("gap:20px" in error for error in spacing_errors(wrong)))

    def test_layout_j_keeps_12px_spacing_between_items(self) -> None:
        html = (ROOT / "assets/package-J-compact-price.html").read_text(encoding="utf-8")
        self.assertEqual(spacing_errors(html), [])

        wrong = html.replace(
            ".shared-benefit__content>div+div{margin-top:12px}",
            ".shared-benefit__content>div+div{margin-top:10px}",
            1,
        )
        self.assertTrue(any("margin-top:12px" in error for error in spacing_errors(wrong)))


if __name__ == "__main__":
    unittest.main()
