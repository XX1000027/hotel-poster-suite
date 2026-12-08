#!/usr/bin/env python3
import importlib.util
import pathlib
import sys


HARNESS = pathlib.Path(__file__).parents[1] / "scripts" / "poster_asset_harness.py"
sys.path.insert(0, str(HARNESS.parent))
SPEC = importlib.util.spec_from_file_location("poster_asset_harness", HARNESS)
module = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(module)


def base_plan(modules):
    return {
        "version": 1,
        "preflight": {"zone1": {"module_section_binding_required": True}},
        "modules": modules,
    }


def zone1_module(module_id, section_id=None):
    item = {
        "id": module_id,
        "asset": "/tmp/example.html",
        "reused_classes": ["gongqu"],
        "required_selectors": [".gongqu"],
        "required_dom_chains": ["gongqu>landscape-frame"],
    }
    if section_id is not None:
        item["section_id"] = section_id
    return item


def main():
    passed = base_plan([
        zone1_module("zone1-a", "section-a"),
        zone1_module("zone1-b", "section-b"),
    ])
    assert not [error for error in module.validate_plan_shape(passed) if "section_id" in error]

    missing = base_plan([zone1_module("zone1-a")])
    assert any("section_id is required" in error for error in module.validate_plan_shape(missing))

    duplicate = base_plan([
        zone1_module("zone1-a", "section-a"),
        zone1_module("zone1-b", "section-a"),
    ])
    assert any("section_id 'section-a' is duplicated" in error for error in module.validate_plan_shape(duplicate))

    parser = module.ContentContractParser()
    try:
        parser.feed('<section data-zone1-section-id="a"><section data-zone1-section-id="b"></section></section>')
    except ValueError as exc:
        assert "nested" in str(exc)
    else:
        raise AssertionError("nested Zone1 sections must fail")

    print("[PASS] Zone1 module/section binding positive and negative regressions")


def load_tests(loader, tests, pattern):
    """Run this script's original cases, including its failure exit status."""
    import unittest

    def run_existing_cases():
        result = main()
        if result not in (None, 0):
            raise AssertionError(f"test_zone1_module_section_binding.py: regression exit status {result}")

    tests.addTest(unittest.FunctionTestCase(run_existing_cases, description=__name__))
    return tests


if __name__ == "__main__":
    main()
