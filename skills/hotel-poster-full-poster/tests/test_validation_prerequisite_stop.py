"""Stale sources must stop before any output-dependent checks execute."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import ExitStack

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import poster_asset_harness as h


class PrerequisiteStopTests(unittest.TestCase):
    def test_stale_sources_stop_but_current_sources_reach_output_checks(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'content.json'
            source.write_text('{}')
            html = root / 'index.html'
            html.write_text('<div class="poster"></div>')
            report = root / 'report.json'
            gate = {'skill': 'test', 'path': str(source), 'sha256': h.sha256(source)}
            for theme in ('default', 'oriental'):
                for stale in (True, False):
                    with self.subTest(theme=theme, stale=stale), ExitStack() as stack:
                        # Isolate the source freshness stage; theme-specific validity
                        # remains covered by its independent existing regressions.
                        plan = {'status': 'frozen-before-render', 'frozen_at_ns': 1,
                                'policy_sha256': h.sha256(h.DEFAULT_POLICY),
                                'full_poster_contract_sha256': h.sha256(h.DEFAULT_FULL_POSTER_CONTRACT),
                                'content_contract': str(source),
                                'content_contract_sha256': 'old' if stale else h.sha256(source),
                                'skill_gate_contracts': [gate], 'theme_under_test': theme}
                        path = root / 'plan.json'
                        path.write_text(json.dumps(plan))
                        for name in ('validate_plan_shape', 'validate_full_poster_contract', 'plan_evidence_errors'):
                            stack.enter_context(patch.object(h, name, return_value=[]))
                        stack.enter_context(patch.object(h, 'discover_gate_contracts', return_value=([gate], [])))
                        stack.enter_context(patch.object(h, 'gate_coverage', return_value={'status': 'covered'}))
                        run = stack.enter_context(patch.object(h, 'run_command'))
                        output = stack.enter_context(patch.object(h, 'validate_poster_theme_and_titles',
                                                                side_effect=RuntimeError('reached-output')))
                        if stale:
                            self.assertEqual(h.validate(path, html, None, report, True), 2)
                            data = json.loads(report.read_text())
                            self.assertEqual(data['status'], 'failed')
                            self.assertEqual(data['deferred_checks']['status'], 'not-run')
                            self.assertEqual(data['validator_results'], [])
                            self.assertEqual(len(data['errors']), 1)
                            self.assertIn('content contract changed', data['errors'][0])
                            output.assert_not_called()
                            run.assert_not_called()
                        else:
                            with self.assertRaisesRegex(RuntimeError, 'reached-output'):
                                h.validate(path, html, None, report, True)
                            output.assert_called_once()


if __name__ == '__main__':
    unittest.main()
