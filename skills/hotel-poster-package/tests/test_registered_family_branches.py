import importlib.util
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('route',ROOT/'scripts/package_route_model.py')
route=importlib.util.module_from_spec(spec);spec.loader.exec_module(route)
class RegisteredBranches(unittest.TestCase):
 def test_existing_default_unchanged(self):
  self.assertEqual(route.registered_family_asset('H','wild-luxury').name,'package-H-wild-luxury.html')
 def test_approved_multi_store(self):
  for layout in ['H','N']:
   self.assertEqual(route.registered_family_asset(layout,'wild-luxury','multi-store').name,f'package-{layout}-multi-store-wild-luxury.html')
 def test_unregistered_branch_rejected(self):
  for layout,branch in [('H','invented'),('B','multi-store')]:
   with self.assertRaises(ValueError): route.registered_family_asset(layout,'wild-luxury',branch)
if __name__=='__main__':unittest.main()
