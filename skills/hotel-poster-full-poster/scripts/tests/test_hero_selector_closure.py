import importlib.util
from pathlib import Path
import unittest
p=Path(__file__).resolve().parents[1]/'poster_asset_harness.py'
s=importlib.util.spec_from_file_location('harness',p);m=importlib.util.module_from_spec(s)
import sys
sys.path.insert(0,str(p.parent));sys.modules[s.name]=m;s.loader.exec_module(m)
class HeroClosure(unittest.TestCase):
 def test_real_template_variants(self):
  asset=p.parents[2]/'hotel-poster-hero/assets/layout-01/hero-layout-01.html'
  css=m.parse_css(asset.read_text(),asset)
  selected=m.asset_selector_closure(css,['hero','hero__frame','hero__frame-title'],['.hero'])
  self.assertIn('.hero--hotel .hero__frame-title',selected)
  self.assertIn('.hero--hotel .hero__frame-title>span',selected)
  self.assertEqual(css['.hero--hotel .hero__frame-title']['display'],'flex')
 def test_scope_and_new_selector(self):
  css={'.variant .hero__frame-title':{'font-size':'120px'},'.room .room__name':{'font-size':'32px'}}
  selected=m.asset_selector_closure(css,['hero__frame-title'],[])
  self.assertEqual(selected,['.variant .hero__frame-title'])
  self.assertNotIn('.invented .hero__frame-title',selected)
if __name__=='__main__':unittest.main()
