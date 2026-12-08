#!/usr/bin/env python3
"""Self-tests for execution evidence and fail-closed matrix behavior."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import sys
import unittest
from unittest.mock import patch
from typing import Optional


RUNNER = pathlib.Path(__file__).with_name("run_regression_test_matrix.py")
ROOT = pathlib.Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location("regression_test_matrix", RUNNER)
MATRIX = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MATRIX)


def owner(command: Optional[dict]) -> dict:
    return {
        "id": "fixture",
        "contract": str(RUNNER),
        "commands": [] if command is None else [command],
    }


class RegressionTestMatrixTests(unittest.TestCase):
    def test_formerly_uncollected_functions_execute_and_propagate_failure(self):
        package_tests = ROOT.parent / 'hotel-poster-package/tests'
        for filename, expected in [('test_layout_a_room_atomicity.py', 4),
                                   ('test_oriental_style_contract.py', 16)]:
            with self.subTest(file=filename):
                spec = importlib.util.spec_from_file_location('entry_fixture', package_tests / filename)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                name = next(name for name in vars(module) if name.startswith('test_'))
                with patch.object(module, name, autospec=True, side_effect=AssertionError('injected failure')) as called:
                    suite = unittest.TestLoader().loadTestsFromModule(module)
                    result = unittest.TestResult()
                    suite.run(result)
                called.assert_called_once()
                self.assertEqual(result.testsRun, expected)
                self.assertEqual(len(result.failures), 1, result.errors)
                self.assertEqual(result.errors, [])

    def test_formerly_uncollected_scripts_execute_and_check_exit_status(self):
        scripts = {
            ROOT / 'tests': ['test_notice_bottom_padding.py', 'test_zone1_module_section_binding.py'],
            ROOT.parent / 'hotel-poster-package/tests': [
                'test_breathing_gradient_contract.py', 'test_layout_l_contract.py',
                'test_layout_l_room_fit_contract.py', 'test_route_validator.py',
                'test_package_route_v2.py', 'test_pdf_html_benchmark.py'],
        }
        for directory, filenames in scripts.items():
            for filename in filenames:
                with self.subTest(file=filename):
                    spec = importlib.util.spec_from_file_location('entry_fixture', directory / filename)
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    for exit_code in (0, 2):
                        with patch.object(module, 'main', return_value=exit_code) as called:
                            suite = unittest.TestLoader().loadTestsFromModule(module)
                            result = unittest.TestResult()
                            suite.run(result)
                        called.assert_called_once()
                        self.assertEqual(result.testsRun, 1)
                        self.assertEqual(len(result.failures), int(exit_code != 0))
                        self.assertEqual(result.errors, [])

    def test_owner_matrix_and_browser_integration_matrix_are_separate(self) -> None:
        owner_matrix = json.loads((ROOT / "references/regression-test-matrix.json").read_text(encoding="utf-8"))
        integration_matrix = json.loads((ROOT / "references/integration-test-matrix.json").read_text(encoding="utf-8"))
        owner_command_ids = {
            command["id"]
            for owner_item in owner_matrix["owners"]
            for command in owner_item["commands"]
        }
        integration_command_ids = {
            command["id"]
            for owner_item in integration_matrix["owners"]
            for command in owner_item["commands"]
        }

        self.assertNotIn("full-poster-cross-module", owner_command_ids)
        self.assertIn("full-poster-cross-module", integration_command_ids)

    def test_real_execution_proof_passes(self) -> None:
        command = {
            "id": "pass",
            "argv": [sys.executable, "-c", "print('Ran 2 tests')"],
            "proof_regex": r"Ran ([0-9]+) tests?",
            "minimum_tests": 2,
        }
        report = MATRIX.execute_matrix({"owners": [owner(command)]}, 10)
        self.assertEqual(report["status"], "passed", report)

    def test_zero_execution_proof_fails(self) -> None:
        command = {
            "id": "zero",
            "argv": [sys.executable, "-c", "print('Ran 0 tests')"],
            "proof_regex": r"Ran ([0-9]+) tests?",
            "minimum_tests": 1,
        }
        report = MATRIX.execute_matrix({"owners": [owner(command)]}, 10)
        self.assertEqual(report["status"], "failed", report)

    def test_missing_owner_runner_fails(self) -> None:
        report = MATRIX.execute_matrix({"owners": [owner(None)]}, 10)
        self.assertEqual(report["summary"]["missing"], 1, report)
        self.assertEqual(report["status"], "failed", report)

    def test_failing_command_fails(self) -> None:
        command = {
            "id": "fail",
            "argv": [sys.executable, "-c", "raise SystemExit(7)"],
            "proof_regex": r"Ran ([0-9]+) tests?",
            "minimum_tests": 1,
        }
        report = MATRIX.execute_matrix({"owners": [owner(command)]}, 10)
        self.assertEqual(report["status"], "failed", report)
        self.assertEqual(report["owners"][0]["commands"][0]["exit_code"], 7)


if __name__ == "__main__":
    unittest.main()
