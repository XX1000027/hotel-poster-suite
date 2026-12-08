#!/usr/bin/env python3
"""Regression coverage for Layout L's edge-balanced room-fit contract."""

from __future__ import annotations

import importlib.util
import pathlib


ROOT = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package")
VALIDATOR_PATH = ROOT / "scripts/validate_package_html.py"
ASSET_PATH = ROOT / "assets/package-L-p10-single-price-roomlist.html"
SPEC = importlib.util.spec_from_file_location("validate_package_html", VALIDATOR_PATH)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


def fit_errors(html: str) -> list[str]:
    errors = VALIDATOR.validate_layout_l(html, VALIDATOR.extract_style_blocks(html))
    return [error for error in errors if "room fit contract" in error]


def layout_l_errors(html: str) -> list[str]:
    return VALIDATOR.validate_layout_l(html, VALIDATOR.extract_style_blocks(html))


def main() -> int:
    good = ASSET_PATH.read_text(encoding="utf-8")
    if fit_errors(good):
        raise AssertionError(f"valid edge-balanced contract rejected: {fit_errors(good)}")
    if layout_l_errors(good):
        raise AssertionError(f"canonical Layout L asset rejected: {layout_l_errors(good)}")

    bad = good.replace(' data-room-side-gap="22"', "", 1)
    errors = fit_errors(bad)
    if not any("data-room-side-gap" in error for error in errors):
        raise AssertionError(f"missing room-fit attribute was accepted: {errors}")

    wrong_stack_gap = good.replace("gap:4px;", "gap:8px;", 1)
    errors = layout_l_errors(wrong_stack_gap)
    if not any("间距必须是 4px" in error for error in errors):
        raise AssertionError(f"Layout L 8px stacked-rule gap was accepted: {errors}")

    print("[ok] Layout L requires the 464px/22px room-fit contract and 4px stacked-rule gap")
    return 0


def load_tests(loader, tests, pattern):
    """Run this script's original cases, including its failure exit status."""
    import unittest

    def run_existing_cases():
        result = main()
        if result not in (None, 0):
            raise AssertionError(f"test_layout_l_room_fit_contract.py: regression exit status {result}")

    tests.addTest(unittest.FunctionTestCase(run_existing_cases, description=__name__))
    return tests


if __name__ == "__main__":
    raise SystemExit(main())
