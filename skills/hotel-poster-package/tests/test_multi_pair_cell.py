import copy
import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('validator',Path(__file__).resolve().parents[1]/'scripts/validate_package_route_v2.py')
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
SOURCE='套餐sku01\n价格：2晚1999元\n房型：【A】双床房\n【B】大床房\nsku03\n价格：2晚2999元\n房型：【C】套房\n【D】双卧房\n权益：早餐\n套餐sku02\n共同权益or单店权益\n使用政策\n预约后使用\n'
class MultiPairCell(unittest.TestCase):
 def setUp(self):
  self.f={'package_groups':[{'id':'g1','prices':[{'id':'p1','label':'2晚1999元'}],'room_groups':[{'id':'r1','rooms':['【A】双床房','【B】大床房'],'price_refs':['p1']}]},{'id':'g2','prices':[{'id':'p2','label':'2晚2999元'}],'room_groups':[{'id':'r2','rooms':['【C】套房','【D】双卧房'],'price_refs':['p2']}]}]}
 def test_two_explicit_pairs_and_four_rooms(self):
  errors,report=v.validate_price_room_ownership(self.f,SOURCE);self.assertEqual(errors,[]);self.assertEqual(report['verified_relationships'],4)
 def test_wrong_price_not_authorized_by_nearby_pair(self):
  self.f['package_groups'][1]['prices'][0]['label']='2晚1999元';self.assertTrue(v.validate_price_room_ownership(self.f,SOURCE)[0])
 def test_missing_room_still_fails(self):
  self.f['package_groups'][0]['room_groups'][0]['rooms'].pop();self.assertTrue(v.validate_price_room_ownership(self.f,SOURCE)[0])
 def test_empty_common_region_does_not_swallow_policy(self):
  observed=v.extract_benefit_ownership(SOURCE);self.assertEqual(observed['shared_text'],'');self.assertEqual(len(observed['skus']),2);self.assertIn('早餐',observed['skus'][0]['benefit_text'])
if __name__=='__main__':unittest.main()
