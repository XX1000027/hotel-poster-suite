#!/usr/bin/env python3
"""Regression coverage for the canonical Layout L geometry and breathing rules."""

from __future__ import annotations

import importlib.util
import pathlib


VALIDATOR_PATH = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py")
SPEC = importlib.util.spec_from_file_location("poster_module_validator", VALIDATOR_PATH)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


def make_html(*, width: int, padding_bottom: int, weight: int, stacked: bool) -> str:
    stack_class = "rule rule--stack" if stacked else "rule"
    return f"""<!doctype html>
<html><head><style>
:root{{--p10-bg:#fff}}
.single-price-roomlist{{width:{width}px;height:155px;display:grid;grid-template-columns:202px 486px;column-gap:22px;background:var(--p10-bg);border-radius:20px;overflow:hidden}}
.single-price-roomlist__price{{position:relative;z-index:1;height:155px;border-radius:20px}}
.single-price-roomlist__nights{{position:absolute;top:32px;text-align:center}}
.single-price-roomlist__amount{{position:absolute;top:78px;left:50%;transform:translateX(-50%);align-items:flex-end}}
.single-price-roomlist__unit{{font:500 29px/1 "PingFang SC"}}
.single-price-roomlist__rooms{{height:155px;display:flex;align-items:center}}
.single-price-roomlist__rooms p{{font:{weight} 28px/42px "PingFang SC";text-align:left;width:464px;max-width:464px}}
.combined-block{{padding:32px 40px {padding_bottom}px;background:linear-gradient(180deg,#fff 35.99%,rgba(255,255,255,.12) 101.72%)}}
.rule.rule--stack{{display:flex;flex-direction:column;align-items:flex-start;gap:4px}}
</style></head><body>
<section class="single-price-roomlist"><div class="single-price-roomlist__price"><div class="single-price-roomlist__nights">2晚</div><div class="single-price-roomlist__amount"><span class="single-price-roomlist__unit">元起</span></div></div><div class="single-price-roomlist__rooms"><p>庭院大床房</p></div></section>
<section class="combined-block"><div class="rules"><div class="{stack_class}">赠送免费房券使用规则：<span>正文</span></div></div></section>
</body></html>"""


def layout_l_errors(html: str) -> list[str]:
    return VALIDATOR.validate_package_layout_l(html, VALIDATOR.style_blocks(html))


def main() -> int:
    good = layout_l_errors(make_html(width=710, padding_bottom=34, weight=500, stacked=True))
    if good:
        raise AssertionError(f"valid Layout L rejected: {good}")

    bad = layout_l_errors(make_html(width=638, padding_bottom=0, weight=600, stacked=False))
    expected = ("710px", "padding-bottom:34px", "Medium 500", "rule--stack")
    for token in expected:
        if not any(token in error for error in bad):
            raise AssertionError(f"missing Layout L regression failure for {token}: {bad}")

    print("[ok] Layout L enforces 710px width, 34px breathing, medium room text and stacked long rules")
    return 0


def load_tests(loader, tests, pattern):
    """Run this script's original cases, including its failure exit status."""
    import unittest

    def run_existing_cases():
        result = main()
        if result not in (None, 0):
            raise AssertionError(f"test_layout_l_contract.py: regression exit status {result}")

    tests.addTest(unittest.FunctionTestCase(run_existing_cases, description=__name__))
    return tests


if __name__ == "__main__":
    raise SystemExit(main())
