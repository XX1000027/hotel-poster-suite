"""Modern theme registration accepts exact assets, still rejects mixed themes."""
import importlib.util,unittest,tempfile,json
from pathlib import Path
ROOT=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location('fixture',ROOT/'tests/test_tongdui_asset_harness.py');F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
class ModernThemeTests(unittest.TestCase):
 def errors(self,**overrides):
  m=F.valid_manifest();font=F.MODULE.THEME_FONT_ASSETS['modern'];m['visual_theme']=dict(id='modern',module_title='full-poster-modern',rooms_header='rooms-modern',package_header='package-modern-family',notice='notice-modern',font_asset=str(font),font_sha256=F.MODULE.file_sha256(font));m['visual_theme'].update(overrides)
  return F.MODULE.preflight_errors(m,F.valid_plan(),Path('/tmp/asset-plan.json'))
 def test_valid(self):self.assertEqual(self.errors(),[])
 def test_wrong_font(self):self.assertTrue(any('font_sha256' in e for e in self.errors(font_sha256='wrong')))
 def test_mixed_header(self):self.assertTrue(any('rooms_header' in e for e in self.errors(rooms_header='rooms-oriental')))
class ModernBrowserTests(unittest.TestCase):
 def test_production_render_accepts_modern_and_rejects_wrong_font(self):
  spec=importlib.util.spec_from_file_location('modern_render',ROOT/'scripts/tongdui_render_validator.py');render=importlib.util.module_from_spec(spec);spec.loader.exec_module(render)
  if not render.chrome_path():self.skipTest('Chrome unavailable')
  css=ROOT.parent/'hotel-poster-full-poster/assets/modern/theme-v2.css'
  with tempfile.TemporaryDirectory() as folder:
   p=Path(folder);(p/'plan.json').write_text('{}');(p/'manifest.json').write_text(json.dumps({'visual_theme':{'id':'modern'},'package':{},'exchange_groups':[]}))
   for broken in [False,True]:
    (p/'index.html').write_text(f'<html><head><link rel="stylesheet" href="{css}"><style>.poster{{width:790px}}'+('.section-title h2{font-family:Arial!important}' if broken else '')+'</style></head><body><main class="poster" data-style-variant="modern"><header class="section-title" data-module-title="package"><h2>套餐详情</h2><div class="section-title__en">PACKAGE DETAILS</div></header></main></body></html>')
    code=render.validate(p/'index.html',p/'plan.json',p/'manifest.json',ROOT/'references/tongdui-render-contract.json',p/'report.json');report=json.loads((p/'report.json').read_text())
    if broken:self.assertNotEqual(code,0);self.assertTrue(any(e['rule'] in ['MODERN-TITLE','TD-MODULE-TITLE-007'] for e in report['errors']))
    else:self.assertEqual(code,0,report)
if __name__=='__main__':unittest.main()
