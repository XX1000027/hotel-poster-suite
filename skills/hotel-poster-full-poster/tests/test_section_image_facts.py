"""Source-bound routing: both zones and themes use the same preflight checks."""
import copy
import json
import unittest

import test_zone1_section_routing as fixtures

harness = fixtures.harness


class SectionImageFactsTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.Zone1SectionRoutingTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def case(self, zone, theme, count=1):
        plan, path = self.fixture.plan(theme, [('layout-5mosaic-3p2l', 2, 3)] * count)
        if zone == 'zone2':
            package = json.loads(path.read_text())
            package['modules']['zone2'] = package['modules'].pop('zone1')
            path.write_text(json.dumps(package))
            plan['preflight']['zone2'] = plan['preflight'].pop('zone1')
            plan['preflight']['module_titles'] = {'zone2': 'standard'}
            # Focus on image binding, not the separately tested Zone2 PDF schema.
            plan.pop('content_contract')
            for module in plan['modules']:
                module['id'] = module['id'].replace('zone1-', 'zone2-')
        return plan, path

    def variants(self):
        return ((zone, theme) for zone in ('zone1', 'zone2') for theme in ('default', 'oriental'))

    def test_correct_and_automatically_derived_facts_pass(self):
        for zone, theme in self.variants():
            for derive in (False, True):
                with self.subTest(zone=zone, theme=theme, derive=derive):
                    plan, path = self.case(zone, theme)
                    decision = plan['preflight'][zone]['layout_decisions'][0]
                    if derive:
                        del decision['image_group']
                        del decision['image_signature']
                    self.assertEqual(harness.preflight_errors(plan, path)[0], [])
                    self.assertEqual(decision['image_group'], 's1')
                    self.assertEqual(decision['image_signature'], {'landscape': 2, 'portrait': 3})

    def test_incorrect_facts_fail_in_both_zones_and_themes(self):
        for zone, theme in self.variants():
            for fault in ('swapped-counts', 'boolean-count', 'negative-count', 'unknown-group',
                          'duplicate-section', 'duplicate-group', 'missing-section', 'ambiguous-group',
                          'stale-dimensions', 'foreign-path', 'duplicate-image', 'bad-candidates'):
                with self.subTest(zone=zone, theme=theme, fault=fault):
                    plan, path = self.case(zone, theme, 2)
                    decisions = plan['preflight'][zone]['layout_decisions']
                    decision = decisions[0]
                    images = json.loads(path.read_text())['modules'][zone]['groups']['s1']['images']
                    decision['source_images'] = [dict(image, width=30 if image['orientation'] == 'landscape' else 20,
                                                    height=20 if image['orientation'] == 'landscape' else 30) for image in images]
                    if fault == 'swapped-counts': decision['image_signature'] = {'landscape': 3, 'portrait': 2}
                    elif fault == 'boolean-count': decision['image_signature']['landscape'] = True
                    elif fault == 'negative-count': decision['image_signature']['landscape'] = -2
                    elif fault == 'unknown-group': decision['image_group'] = 'missing'
                    elif fault == 'duplicate-section': decisions[1]['section_id'] = decision['section_id']
                    elif fault == 'duplicate-group': decisions[1]['image_group'] = 's1'
                    elif fault == 'missing-section': decisions.pop()
                    elif fault == 'ambiguous-group': del decision['image_group']
                    elif fault == 'stale-dimensions': decision['source_images'][0]['width'] = 999
                    elif fault == 'foreign-path': decision['source_images'][0]['path'] = '/not-in-this-group.png'
                    elif fault == 'duplicate-image': decision['source_images'][0] = copy.deepcopy(decision['source_images'][1])
                    elif fault == 'bad-candidates': decision['eligible_layouts'] = 1
                    self.assertTrue(harness.preflight_errors(plan, path)[0])

    def test_content_binding_is_reused_and_conflicts_fail(self):
        for zone, theme in self.variants():
            with self.subTest(zone=zone, theme=theme):
                plan, path = self.case(zone, theme, 2)
                block = plan['preflight'][zone]
                content = {zone: {'sections': [{'id': 'z1-s1', 'source_group': 's1'},
                                             {'id': 'z1-s2', 'source_group': 's2'}]}}
                for decision in block['layout_decisions']:
                    del decision['image_group']
                self.assertEqual(harness.bind_section_image_facts(block, json.loads(path.read_text()), zone, content), [])
                block['layout_decisions'][0]['image_group'] = 's2'
                errors = harness.bind_section_image_facts(block, json.loads(path.read_text()), zone, content)
                self.assertTrue(any('conflicts with content source_group' in e for e in errors), errors)
                block['layout_decisions'][0]['section_id'] = 'unknown-section'
                errors = harness.bind_section_image_facts(block, json.loads(path.read_text()), zone, content)
                self.assertTrue(any('absent from the content contract' in e for e in errors), errors)

    def test_missing_source_file_returns_errors_instead_of_crashing(self):
        for zone, theme in self.variants():
            with self.subTest(zone=zone, theme=theme):
                plan, path = self.case(zone, theme)
                package = json.loads(path.read_text())
                package['modules'][zone]['groups']['s1']['images'][0]['path'] = str(path.parent / 'missing.png')
                path.write_text(json.dumps(package))
                errors = harness.preflight_errors(plan, path)[0]
                self.assertTrue(any('source image does not exist' in e for e in errors), errors)

    def test_wrong_layout_still_fails_after_automatic_signature_derivation(self):
        for zone, theme in self.variants():
            with self.subTest(zone=zone, theme=theme):
                plan, path = self.case(zone, theme)
                decision = plan['preflight'][zone]['layout_decisions'][0]
                del decision['image_signature']
                decision['eligible_layouts'].append('f6')
                decision['selected'] = 'f6'
                errors = harness.preflight_errors(plan, path)[0]
                self.assertTrue(any('layout-5mosaic-3p2l' in e for e in errors), errors)

    def test_zero_count_alias_does_not_bypass_exact_signature_route(self):
        for zone, theme in self.variants():
            with self.subTest(zone=zone, theme=theme):
                plan, path = self.case(zone, theme)
                decision = plan['preflight'][zone]['layout_decisions'][0]
                decision['image_signature']['square'] = 0
                self.assertEqual(harness.preflight_errors(plan, path)[0], [])
                decision['image_signature']['square'] = 0
                decision['eligible_layouts'].append('f6')
                decision['selected'] = 'f6'
                self.assertTrue(any('layout-5mosaic-3p2l' in e for e in harness.preflight_errors(plan, path)[0]))


if __name__ == '__main__':
    unittest.main()
