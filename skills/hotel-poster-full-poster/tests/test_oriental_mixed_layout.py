import copy,importlib.util,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'tests'))
import poster_asset_harness as h
from test_zone1_section_routing import Zone1SectionRoutingTests
spec=importlib.util.spec_from_file_location('module_checker',Path("/__HOTEL_POSTER_SUITE__/agent") / 'hooks/poster-module-validator.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
class MixedLayoutTests(Zone1SectionRoutingTests):
 def mixed_plan(self, mixed=True):
  token='oriental-s1-landscape-triple-portrait' if mixed else 'oriental-s1-double-landscape'
  plan,images=self.plan('oriental',[('layout-triple',1 if mixed else 2,3 if mixed else 0)])
  z=plan['preflight']['zone1'];z['style_variant']='oriental';z['layout_decisions'][0].update(selected=token,eligible_layouts=[token])
  m=plan['modules'][0];m.update(asset=str(h.ORIENTAL_ZONE1_RECIPES[token][0]),reused_classes=list(h.ORIENTAL_ZONE1_S1_CLASSES),required_selectors=list(h.ORIENTAL_ZONE1_S1_SELECTORS),required_dom_chains=list(h.ORIENTAL_ZONE1_S1_CHAINS))
  plan["integrity_contract"]={"module_copy_contract":{"zone1":{"semantic_side_labels":[{"section_id":"z1-s1","side":side,"text":word,"source_quote":"测试来源正文","reason":"fixture source phrase"} for side,word in [("left","测试"),("right","来源")]]}}}
  return plan,images
 def test_both_exact_routes_pass(self):
  for mixed in [False,True]:
   p,i=self.mixed_plan(mixed);self.assertEqual(h.preflight_errors(p,i)[0],[])
 def test_wrong_asset_is_rejected(self):
  p,i=self.mixed_plan();p['modules'][0]['asset']=str(h.ORIENTAL_ZONE1_S1_ASSET);self.assertTrue(any('asset does not match' in e for e in h.preflight_errors(p,i)[0]))
 def test_wrong_signature_is_rejected(self):
  p,i=self.mixed_plan();p['preflight']['zone1']['layout_decisions'][0]['image_signature']={'landscape':2,'portrait':0};self.assertTrue(h.preflight_errors(p,i)[0])
 def test_atomic_assets_and_negative_geometry(self):
  for asset,_ in h.ORIENTAL_ZONE1_RECIPES.values():self.assertEqual(v.validate_zone1(asset,asset.read_text()),[])
  asset=h.ORIENTAL_ZONE1_MIXED_ASSET;s=asset.read_text();self.assertTrue(v.validate_zone1(asset,s.replace('gap:10px','gap:16px')));self.assertTrue(v.validate_zone1(asset,s.replace('data-photo-orientation="portrait"','data-photo-orientation="landscape"',1)))
if __name__=='__main__':unittest.main()
