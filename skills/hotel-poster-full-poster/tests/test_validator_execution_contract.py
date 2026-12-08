import importlib.util
from pathlib import Path
import sys
import unittest


SCRIPT_DIR = Path(__file__).parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
SPEC = importlib.util.spec_from_file_location("poster_asset_harness", SCRIPT_DIR / "poster_asset_harness.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)


class ValidatorExecutionContractTests(unittest.TestCase):
    def test_package_family_regressions_complete_without_failures(self):
        # Include the existing family/route cases in the normal unittest entry;
        # do not depend on the separate browser-heavy regression runner.
        from run_regression_tests import run_package_family_cases
        self.assertEqual(run_package_family_cases(), [])

    def setUp(self):
        self.plan = {
            "modules": [{"id": "package-main", "package_route": {"source_pdf": "/__HOTEL_POSTER_SUITE__/home/Desktop/雨崩慢山MANSHAN·金雪篝火私汤庄园.pdf"}}],
            "validators": ["package", "package-route", "full-poster"],
        }

    def test_passes_with_flag_and_package_validator(self):
        self.assertEqual(MODULE.validator_execution_errors(self.plan, True), [])

    def test_rejects_missing_run_validators_flag(self):
        errors = MODULE.validator_execution_errors(self.plan, False)
        self.assertTrue(any("--run-validators" in error for error in errors))

    def test_rejects_omitted_package_validator(self):
        self.plan["validators"] = ["full-poster"]
        errors = MODULE.validator_execution_errors(self.plan, True)
        self.assertTrue(any("package validator" in error for error in errors))

    def test_rejects_omitted_package_route_validator(self):
        self.plan["modules"][0]["package_route"]["replay_required"] = True
        self.plan["validators"] = ["package", "full-poster"]
        errors = MODULE.validator_execution_errors(self.plan, True)
        self.assertTrue(any("package-route" in error for error in errors))

    def test_allows_omitted_package_route_when_asset_is_unchanged(self):
        self.plan["modules"][0]["package_route"]["replay_required"] = False
        self.plan["validators"] = ["package", "full-poster"]
        self.assertEqual(MODULE.validator_execution_errors(self.plan, True), [])

    def test_oriental_requires_semantic_validator(self):
        self.plan["preflight"] = {"poster_style": {"id": "oriental"}}
        errors = MODULE.validator_execution_errors(self.plan, True)
        self.assertTrue(any("oriental-semantic" in error for error in errors))

    def test_oriental_semantic_validator_declared_passes(self):
        self.plan["preflight"] = {"poster_style": {"id": "oriental"}}
        self.plan["validators"].append("oriental-semantic")
        self.assertEqual(MODULE.validator_execution_errors(self.plan, True), [])


if __name__ == "__main__":
    unittest.main()
