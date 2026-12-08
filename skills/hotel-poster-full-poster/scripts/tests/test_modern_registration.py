import copy,json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import poster_asset_harness as h
class ModernRegistration(unittest.TestCase):
 def setUp(self):
  self.contract=json.loads((ROOT/'references/full-poster-contract.json').read_text())
  self.model=h.package_route_model();self.asset=self.model.registered_family_asset('F','modern')
  self.module={'id':'package-modern','asset':str(self.asset),'package_group':'modern-reference','package_family':{'layout':'F','variant':'modern','provided_roles':['price-room','benefits','rules']},'reused_classes':['tiers'],'required_selectors':['[data-package-style="modern"] .tiers'],'required_dom_chains':['.tiers > .tier']}
 def test_registered_complete_family_and_role_loss(self):
  text=self.asset.read_text();plan={'modules':[self.module]}
  self.assertEqual(h.validate_package_family_output(plan,text,None),[])
  self.assertTrue(h.validate_package_family_output(plan,text.replace('data-package-role="rules"','data-role="rules"'),None))
  self.assertTrue(h.validate_package_family_output(plan,text.replace('data-layout="F"','data-layout="A"'),None))
 def test_modern_cannot_borrow_another_family(self):
  plan={'version':1,'modules':[copy.deepcopy(self.module)]}
  errors=h.validate_plan_shape(plan)
  self.assertFalse(any('must use registered asset' in e or 'requires layout and variant' in e for e in errors))
  plan['modules'][0]['asset']=str(self.model.default_family_assets('F')[0])
  self.assertTrue(any('must use registered asset' in e for e in h.validate_plan_shape(plan)))
  with self.assertRaises(ValueError):self.model.registered_family_asset('A','modern')
 def test_opener_style_isolation(self):
  zone={'style_variant':'modern','opener_title_mode':'single','opener_title':{'source':'未迟·山下四时','display_lines':['未迟·山下四时'],'font_size_px':64}}
  self.assertEqual(h.validate_opener_title(zone,self.contract),[])
  zone['style_variant']='default';self.assertTrue(h.validate_opener_title(zone,self.contract))
  zone['opener_title']['font_size_px']=44;self.assertEqual(h.validate_opener_title(zone,self.contract),[])
  zone['style_variant']='modern';zone['opener_title']['font_size_px']=99;self.assertTrue(h.validate_opener_title(zone,self.contract))
if __name__=='__main__':unittest.main()
