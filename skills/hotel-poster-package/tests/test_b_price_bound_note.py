import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from package_benefit_scope import validate_benefit_scope
spec = importlib.util.spec_from_file_location('package_route_model', ROOT/'scripts/package_route_model.py')
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)


class BPriceBoundNoteTest(unittest.TestCase):
    def test_b_is_compatible_with_explicit_price_bound_note(self):
        facts = {'version':2, 'grouping':{'dimension':'none'},
                 'package_groups':[{'id':'s1','title':'高级房','presentation':'explicit_room_groups',
                                    'prices':[{'id':'p1','label':'1晚499元起'},{'id':'p2','label':'2晚799元起'}],
                                    'room_groups':[{'id':'r1','rooms':['高级大床房','高级双床房'],'price_refs':['p1','p2']}]}],
                 'benefits':{'scope':'mixed','bindings':[{'id':'b2','scope':'per_price','price_refs':['p2'],
                                                          'items':[{'label':'温泉票二选一','evidence_quote':'2晚套餐专享'}]}]},
                 'rules':{'scope':'shared_all'}}
        self.assertEqual(model.rank_candidates_v2(facts), ['M', 'B', 'O'])
        good='<div data-package-role="benefits" data-price-refs="p2">温泉票二选一<strong>2晚套餐专享</strong></div>'
        bad='<div data-package-role="benefits" data-price-refs="p1">温泉票二选一<strong>2晚套餐专享</strong></div>'
        self.assertEqual(validate_benefit_scope(good,facts),[])
        self.assertTrue(validate_benefit_scope(bad,facts))


if __name__ == '__main__':
    unittest.main()
