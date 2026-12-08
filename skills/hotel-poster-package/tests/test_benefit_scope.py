import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from package_benefit_scope import validate_benefit_scope
REGRESSION_CASES=['shared-once-pass','shared-duplicated-fail','shared-missing-fail','exclusive-bound-pass','exclusive-merged-fail']
class ScopeTests(unittest.TestCase):
 def test_shared(self):
  f={'benefits':{'scope':'shared_all','items':['POLA洗护','厨房']}}
  h='<div data-package-role="benefits">POLA洗护 厨房</div>'
  self.assertEqual(validate_benefit_scope(h,f),[])
  self.assertTrue(validate_benefit_scope(h+h,f))
  self.assertTrue(validate_benefit_scope('',f))
 def test_exclusive(self):
  f={'benefits':{'scope':'per_price','bindings':[{'price_refs':['p1'],'items':['早餐']},{'price_refs':['p2'],'items':['晚餐']}]}}
  h='<div data-package-role="benefits" data-price-refs="p1">早餐</div><div data-package-role="benefits" data-price-refs="p2">晚餐</div>'
  self.assertEqual(validate_benefit_scope(h,f),[])
  self.assertTrue(validate_benefit_scope('<div data-package-role="benefits">早餐晚餐</div>',f))
if __name__=='__main__':unittest.main()
