import sys,unittest
REGRESSION_CASES = ['package-n-rule-merge-pass', 'package-n-rule-coverage-fail']
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from package_rule_merge import merge_rules,validate_rule_coverage
class Rules(unittest.TestCase):
    def test_common_and_private(self):
        common={'key':'使用日期','value':'来源日期','condition':''}
        special={'key':'加价规则','value':'来源补差','condition':'仅周六'}
        source=[{'sku_id':'a','rules':[common,special]},{'sku_id':'b','rules':[common]}]
        result=merge_rules(source)
        self.assertEqual(result[0]['sku_refs'],['a','b'])
        self.assertTrue(validate_rule_coverage(source,result))
        self.assertFalse(validate_rule_coverage(source,result+[result[0]]))
        self.assertFalse(validate_rule_coverage(source,result[:1]))
        result[1]['sku_refs'].append('b')
        self.assertFalse(validate_rule_coverage(source,result))
    def test_same_text_different_condition(self):
        source=[{'sku_id':x,'rules':[{'key':'预约','value':'提前预约','condition':x}]} for x in ['a','b']]
        self.assertEqual(len(merge_rules(source)),2)
    def test_unknown(self):
        with self.assertRaises(ValueError):merge_rules([{'sku_id':'a'}])
if __name__=='__main__':unittest.main()
