import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from poster_asset_harness import effective_validators, validation_outcome

class FinalValidationScopeTests(unittest.TestCase):
    def test_selected_modules_cannot_be_omitted_or_duplicated(self):
        for theme in ('default', 'oriental'):
            plan = {'preflight': {'poster_style': {'id': theme}},
                    'validators': ['package', 'package'],
                    'modules': [{'id': name} for name in
                                ('package-main', 'zone1-s1', 'zone1-s2',
                                 'zone2-facilities', 'rooms-main', 'notice-main')]}
            self.assertEqual(effective_validators(plan),
                             ['package', 'zone1', 'zone2', 'rooms', 'notice', 'full-poster'])
    def test_unused_modules_not_added(self):
        self.assertEqual(effective_validators({'validators': [], 'modules': [{'id': 'rooms-main'}]}),
                         ['rooms', 'full-poster'])
    def test_html_success_is_not_delivery_success(self):
        self.assertEqual(validation_outcome([], None), 'html-validated')
        self.assertEqual(validation_outcome([], Path('preview.png')), 'passed')
        self.assertEqual(validation_outcome(['missing PNG'], Path('preview.png')), 'failed')
        self.assertEqual(validation_outcome(['bad HTML'], None), 'failed')

if __name__ == '__main__':
    unittest.main()
