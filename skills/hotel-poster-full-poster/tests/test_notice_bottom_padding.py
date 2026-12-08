#!/usr/bin/env python3
"""Regression coverage for full-poster Notice ending space."""

from __future__ import annotations

import importlib.util
import pathlib


VALIDATOR = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py")
SPEC = importlib.util.spec_from_file_location("poster_module_validator", VALIDATOR)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def main() -> int:
    html = '<section class="notice-section"></section>'
    cases = [
        ("default-80", ".notice-section{padding:0 40px 80px}", True),
        ("asset-84", ".notice-section{padding:0 40px 84px}", True),
        ("user-120", ".notice-section{padding:0 40px 120px}", True),
        ("too-small-79", ".notice-section{padding:0 40px 79px}", False),
    ]
    failures = []
    for name, css, expected in cases:
        actual = MODULE.has_notice_bottom_padding_min(html, css)
        if actual != expected:
            failures.append(f"{name}: expected {expected}, got {actual}")
    if failures:
        for failure in failures:
            print(f"[FAIL] {failure}")
        return 2
    print(f"[ok] {len(cases)} Notice bottom-padding cases passed")
    return 0


def load_tests(loader, tests, pattern):
    """Run this script's original cases, including its failure exit status."""
    import unittest

    def run_existing_cases():
        result = main()
        if result not in (None, 0):
            raise AssertionError(f"test_notice_bottom_padding.py: regression exit status {result}")

    tests.addTest(unittest.FunctionTestCase(run_existing_cases, description=__name__))
    return tests


if __name__ == "__main__":
    raise SystemExit(main())
