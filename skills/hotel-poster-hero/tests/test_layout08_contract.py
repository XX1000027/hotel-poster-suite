import json
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'hotel-poster-full-poster/scripts'))
import skill_gate_contract
import poster_asset_harness
import poster_render_validator


class Layout08ContractTests(unittest.TestCase):
    def test_registered_assertion_and_contract(self):
        path = ROOT / 'references/gate-contract.json'
        contract = json.loads(path.read_text())
        self.assertEqual(skill_gate_contract.validate_contract(contract, path), [])
        rule = next(r for r in contract['rules'] if r['id'] == 'HERO-HTML-LAYOUT08-019')
        self.assertIn(rule['assert']['type'], skill_gate_contract.SUPPORTED_ASSERTS)
        probe = poster_render_validator.build_probe({}, {}, [rule])
        self.assertIn('Layout08 max 7 characters per line', probe)
        self.assertIn('HERO-HTML-LAYOUT08-019', probe)

    def test_layout_selection_capacity(self):
        for title, valid in [('山海之境', True), ('那拉提云杉隐宿', True), ('山海之境温泉度假民宿', True), ('一二三四五六七八九十甲乙丙丁戊', False)]:
            plan = {'modules': [{'asset': str(ROOT / 'assets/layout-08/hero-layout-08.html')}],
                    'preflight': {'hero_html': {'layout_id': 'html-hero-08', 'mode': 'html-photo', 'visible_title': title,
                                              'title_lines': [title] if len(title) <= 7 else [title[:7], title[7:]],
                                              'bottom_fade': 'on'}}}
            # Isolate selection from the separately tested actual-photo evidence rule.
            with patch('hero_subject_review.validate_review', return_value=[]):
                self.assertEqual(not poster_asset_harness.validate_html_hero_selection(plan), valid)
                plan['preflight']['hero_html']['title_lines'] = ['漏字']
                self.assertTrue(poster_asset_harness.validate_html_hero_selection(plan))


if __name__ == '__main__':
    unittest.main()
