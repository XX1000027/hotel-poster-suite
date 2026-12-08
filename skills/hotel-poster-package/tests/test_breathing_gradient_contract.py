#!/usr/bin/env python3
"""Regression coverage for Package A's visible breathing-gradient contract."""

from __future__ import annotations

import importlib.util
import pathlib
import tempfile


VALIDATOR_PATH = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py")
SPEC = importlib.util.spec_from_file_location("poster_module_validator", VALIDATOR_PATH)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


def make_html(background: str) -> str:
    return f"""<!doctype html>
<html><head><style>
.combined-block--breathing{{padding-bottom:34px;background:{background}}}
.rules{{padding-bottom:0}}
</style></head><body>
<!-- ASSET-SOURCE: /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/package-A-yuemushan.html -->
<section class="combined-block combined-block--breathing" data-package-state="breathing">
  <div class="benefits"></div><div class="rules"></div>
</section>
</body></html>"""


def breathing_errors(html: str) -> list[str]:
    # The production entry reads the file: supply the same fixture on disk.
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "fixture.html"
        path.write_text(html, encoding="utf-8")
        violations = VALIDATOR.validate_package(path, html)
    return [
        item
        for item in violations
        if "实色支撑层" in item or "不透明纯色 fallback" in item
    ]


def main() -> int:
    visible = make_html(
        "linear-gradient(180deg,#fff 0%,rgba(255,255,255,.1) 100%) "
        "bottom/100% 240px no-repeat,"
        "linear-gradient(#fff,#fff) top/100% calc(100% - 240px) no-repeat"
    )
    hidden = make_html(
        "linear-gradient(180deg,#fff 0%,rgba(255,255,255,.1) 100%) "
        "bottom/100% 240px no-repeat,#fff"
    )

    visible_errors = breathing_errors(visible)
    hidden_errors = breathing_errors(hidden)
    if visible_errors:
        raise AssertionError(f"valid visible gradient was rejected: {visible_errors}")
    if len(hidden_errors) != 2:
        raise AssertionError(f"opaque fallback was not fully blocked: {hidden_errors}")

    print("[ok] Package A breathing gradient keeps its 240px tail visibly transparent")
    return 0


def load_tests(loader, tests, pattern):
    """Run this script's original cases, including its failure exit status."""
    import unittest

    def run_existing_cases():
        result = main()
        if result not in (None, 0):
            raise AssertionError(f"test_breathing_gradient_contract.py: regression exit status {result}")

    tests.addTest(unittest.FunctionTestCase(run_existing_cases, description=__name__))
    return tests


if __name__ == "__main__":
    raise SystemExit(main())
