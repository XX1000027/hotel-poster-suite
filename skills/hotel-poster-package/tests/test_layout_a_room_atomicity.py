#!/usr/bin/env python3
"""Regression coverage for atomic Layout A room-name wrapping."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


def load_tests(loader, tests, pattern):
    """Expose existing function assertions to the registered unittest entry."""
    tests.addTests(unittest.FunctionTestCase(fn, description=name)
                   for name, fn in sorted(globals().items())
                   if name.startswith('test_') and callable(fn))
    return tests


VALIDATOR = Path(__file__).parents[1] / "scripts" / "validate_package_html.py"
SPEC = importlib.util.spec_from_file_location("package_validator", VALIDATOR)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)


BASE_CSS = """
.room-text{display:inline-block;text-align:left;font:400 24px/1.5 sans-serif;padding-left:18px;padding-right:18px}
.card__head > div:first-child{flex:0 0 42%}.card__head > div:last-child{flex:0 0 58%}
.card__col:first-child{flex:0 0 42%}.card__col:last-child{flex:0 0 58%}
"""


def validate(room_html: str, span_css: str) -> list[str]:
    html = f'<style>{BASE_CSS}{span_css}</style><div data-layout="A"><p class="room-text">{room_html}</p></div>'
    return MODULE.validate_layout_a(html, f"{BASE_CSS}{span_css}")


def test_package_a_room_atomic_pass():
    errors = validate('<span>木槿星空亲子房、</span><span>渡夏星空露台大床房</span>', '.room-text > span{display:inline-block;white-space:nowrap}')
    assert errors == []


def test_package_a_room_multi_name_span_fails():
    errors = validate('<span>木槿星空亲子房、渡夏星空露台大床房</span>', '.room-text > span{display:inline-block;white-space:nowrap}')
    assert any("一个完整房型" in error for error in errors)


def test_package_a_room_nowrap_missing_fails():
    errors = validate('<span>木槿星空亲子房</span>', '.room-text > span{display:inline-block}')
    assert any("white-space:nowrap" in error for error in errors)


def test_package_a_room_forced_block_fails():
    errors = validate('<span>大床房/</span><span>双床房</span>', '.room-text > span{display:block;white-space:nowrap}')
    assert any("display:inline-block" in error for error in errors)
