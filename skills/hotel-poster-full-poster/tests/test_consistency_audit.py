"""Regression checks for audit coverage, not poster design rules."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('consistency_audit', ROOT / 'scripts/audit_skill_consistency.py')
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)
VALIDATOR = ROOT.parents[1] / 'hooks/poster-module-validator.py'


class ConsistencyAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        (self.root / 'asset.html').write_text('<div data-layout="sample">内容</div>')

    def audit(self, assets):
        return AUDIT.audit_rule(self.root, {'id': 'TEST', 'consistency': {'assets': assets}}, VALIDATOR)

    def test_list_assets_pass_with_recorded_checks(self):
        checks, errors = self.audit([{'path': 'asset.html', 'contains': ['data-layout="sample"']}])
        self.assertEqual(errors, [])
        self.assertEqual(len(checks), 1)
        self.assertEqual(checks[0]['surface'], 'asset')
        self.assertEqual(checks[0]['verification'], 'text-anchors')

    def test_list_missing_file_fails(self):
        checks, errors = self.audit([{'path': 'missing.html', 'contains': ['sample']}])
        self.assertEqual(checks, [])
        self.assertTrue(any('file missing' in error for error in errors), errors)

    def test_list_missing_token_fails(self):
        checks, errors = self.audit([{'path': 'asset.html', 'contains': ['removed-layout']}])
        self.assertEqual(checks, [])
        self.assertTrue(any('missing tokens' in error for error in errors), errors)

    def test_malformed_assets_cannot_silently_pass(self):
        for assets in ('asset.html', [], [None], [{}], {}, {'glob': '*.html'}):
            with self.subTest(assets=assets):
                self.assertTrue(self.audit(assets)[1])

    def test_glob_still_executes_validator_and_propagates_failure(self):
        for code in (0, 2):
            with self.subTest(code=code), patch.object(AUDIT.subprocess, 'run', return_value=
                    subprocess.CompletedProcess([], code, 'diagnostic', '')) as run:
                checks, errors = self.audit({'glob': '*.html', 'module': 'zone1'})
                run.assert_called_once()
                self.assertEqual(run.call_args.args[0][-2:], ['zone1', str(self.root / 'asset.html')])
                self.assertEqual(bool(errors), code != 0)
                if code == 0:
                    self.assertEqual(checks[0]['verification'], 'module-validator')

    def test_empty_glob_fails(self):
        with patch.object(AUDIT.subprocess, 'run') as run:
            self.assertTrue(self.audit({'glob': '*.missing', 'module': 'zone1'})[1])
            run.assert_not_called()

    def test_real_optional_copy_asset_cannot_disappear_unnoticed(self):
        skill = ROOT.parent / 'hotel-poster-zone1-narrative'
        contract = json.loads((skill / 'references/gate-contract.json').read_text())
        rule = next(r for r in contract['rules'] if r['id'] == 'ZONE1-PDF-COPY-OPTIONAL-025')
        checks, errors = AUDIT.audit_rule(skill, rule, VALIDATOR)
        self.assertEqual(errors, [])
        self.assertTrue(any(c['surface'] == 'asset' for c in checks))
        broken = copy.deepcopy(rule)
        broken['consistency']['assets'][0]['path'] = str(self.root / 'missing.html')
        self.assertTrue(AUDIT.audit_rule(skill, broken, VALIDATOR)[1])

    def test_zone2_interpolated_message_trace_and_behavior(self):
        skill = ROOT.parent / 'hotel-poster-zone2-facilities'
        contract = json.loads((skill / 'references/gate-contract.json').read_text())
        rule = next(r for r in contract['rules'] if r['id'] == 'ZONE2-FIVE-MOSAIC-2L3P-019')
        self.assertEqual(AUDIT.audit_rule(skill, rule, VALIDATOR)[1], [])
        spec = importlib.util.spec_from_file_location('existing_mosaic_cases', ROOT / 'tests/run_regression_tests.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.run_zone2_five_mosaic_cases(), [])


if __name__ == '__main__':
    unittest.main()
