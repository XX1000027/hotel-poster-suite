REGRESSION_CASES=['all-layouts-theme-photo-pass', 'all-layouts-internal-overrides-fail', 'explicit-property-change-pass', 'fabricated-reference-fail']
import importlib.util,json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('fidelity',ROOT/'scripts/layout_fidelity.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Fidelity(unittest.TestCase):
 def test_all_registered_assets_and_variants(self):
  paths=[]
  for layout in json.loads((ROOT/'assets/layout-registry.json').read_text())['active']:
   paths.append(layout['asset']);paths.extend(v['asset'] for v in layout.get('variants',{}).values() if v.get('asset'))
  for asset in paths:
   self.assertTrue((ROOT/asset).is_file())
   def check(sel,prop,**kw):return m.validate({'modules':[{'asset':str(ROOT/asset),'allowed_css_overrides':[dict(selector=sel,property=prop,source='full-poster-contract',reason='野奢主题、空气感',**kw)]}]})
   with self.subTest(asset=asset):
    self.assertFalse(check('.photo','top'))
    self.assertFalse(check('.price','color'))
    for sel,prop in [('.price','top'),('.hotel','font-size'),('.place','display'),('.hero__logo','opacity'),('.title','letter-spacing'),('.hero__top','justify-content')]:self.assertTrue(check(sel,prop))
    self.assertFalse(check('.price','top',authorization={'kind':'user','quote':'价格下移20px','requested_change':'price.top +20px'}))
    self.assertTrue(check('.price','top',authorization={'kind':'layout-reference','path':'references/layout-06.md','quote':'fabricated permission'}))
if __name__=='__main__':unittest.main()
