import copy
import unittest
from test_package_route_v2 import validator, base_facts

SOURCE = '套餐sku 1\n房型A/房型B\n价格：1晚999元、2晚1799元\n房型：房型A/房型B\n共同权益or单店权益\n早餐\n使用政策\n有效期内使用\n'


class SourceAmendmentTests(unittest.TestCase):
    def setUp(self):
        self.facts = base_facts()
        self.facts['package_groups'][0]['prices'][0]['label'] = '1晚899元'
        self.entry = dict(target='/package_groups/0/prices/0/label', context='价格：1晚999元、2晚1799元', before='1晚999元', after='1晚899元', source='user-current-turn', instruction_ref='task:example/turn:2', instruction_quote='单晚改为899元，两晚不变')
        self.facts['source_amendments'] = [self.entry]

    def test_approved_price_passes_and_untouched_values_remain(self):
        source, errors, applied = validator.resolve_effective_source(SOURCE, self.facts)
        self.assertEqual(errors, [])
        self.assertEqual(len(applied), 1)
        self.assertEqual(source, SOURCE.replace('1晚999元', '1晚899元'))
        self.assertEqual(validator.validate_price_room_ownership(self.facts, source)[0], [])

    def test_no_amendment_does_not_allow_new_price(self):
        del self.facts['source_amendments']
        source, errors, _ = validator.resolve_effective_source(SOURCE, self.facts)
        self.assertEqual(source, SOURCE)
        self.assertTrue(validator.validate_price_room_ownership(self.facts, source)[0])

    def test_unapproved_other_price_and_benefit_still_fail(self):
        self.facts['package_groups'][0]['prices'][1]['label'] = '2晚1599元'
        source, errors, _ = validator.resolve_effective_source(SOURCE, self.facts)
        self.assertFalse(errors)
        self.assertTrue(validator.validate_price_room_ownership(self.facts, source)[0])
        self.facts['benefits']['shared_items'] = [{'label': '晚餐', 'evidence_quote': '晚餐'}]
        self.assertTrue(validator.validate_benefit_ownership(self.facts, source)[0])

    def test_missing_evidence_ambiguous_context_and_stale_old_value_fail(self):
        for key, value in [('instruction_ref', ''), ('source', 'agent'), ('before', '1晚888元'), ('context', '不存在'), ('target', '/package_groups/0/id')]:
            facts = copy.deepcopy(self.facts); facts['source_amendments'][0][key] = value
            source, errors, applied = validator.resolve_effective_source(SOURCE, facts)
            self.assertTrue(errors, key); self.assertEqual(source, SOURCE); self.assertEqual(applied, [])
        self.assertTrue(validator.resolve_effective_source(SOURCE + SOURCE, self.facts)[1])

    def test_latest_explicit_change_wins_and_stale_final_fact_fails(self):
        later = dict(self.entry, context='价格：1晚899元、2晚1799元', before='1晚899元', after='1晚889元', instruction_ref='task:example/turn:3', instruction_quote='再改为889元')
        self.facts['source_amendments'].append(later)
        self.assertTrue(validator.resolve_effective_source(SOURCE, self.facts)[1])
        self.facts['package_groups'][0]['prices'][0]['label'] = '1晚889元'
        source, errors, _ = validator.resolve_effective_source(SOURCE, self.facts)
        self.assertFalse(errors); self.assertIn('1晚889元', source)

    def test_benefit_and_policy_updates_are_local(self):
        self.facts['benefits']['shared_items'] = [{'label': '双人早餐', 'evidence_quote': '双人早餐'}]
        self.facts['rules']['items'] = [{'label': '预约后使用', 'evidence_quote': '预约后使用'}]
        for target, before, after in [('/benefits/shared_items/0/label', '早餐', '双人早餐'), ('/rules/items/0/label', '有效期内使用', '预约后使用')]:
            self.facts['source_amendments'].append(dict(self.entry, target=target, before=before, after=after, context=before, instruction_quote='改为' + after))
        source, errors, _ = validator.resolve_effective_source(SOURCE, self.facts)
        self.assertFalse(errors)
        self.assertFalse(validator.validate_benefit_ownership(self.facts, source)[0])
        self.assertFalse(validator.validate_rule_ownership(self.facts, source)[0])

    def test_whitespace_reflow_keeps_scope(self):
        source, errors, _ = validator.resolve_effective_source(SOURCE.replace('1晚999元', '1 晚 999 元'), self.facts)
        self.assertFalse(errors); self.assertIn('1晚899元', source)


if __name__ == '__main__':
    unittest.main()
