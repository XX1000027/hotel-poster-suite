"""Wild theme integration tests; fixtures are not production poster acceptance."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).parents[1]
def load(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
F=load(ROOT/'tests/test_tongdui_asset_harness.py','wild_fixture')
R=load(ROOT/'scripts/tongdui_render_validator.py','wild_render')
FONT=F.MODULE.THEME_FONT_ASSETS['wild-luxury']
def theme():
 return dict(id='wild-luxury',module_title='full-poster-wild-luxury',rooms_header='rooms-wild-luxury',package_header='package-wild-luxury-family',notice='notice-wild-luxury',font_asset=str(FONT),font_sha256=F.MODULE.file_sha256(FONT))
class WildContractTest(unittest.TestCase):
 def errors(self,**changes):
  manifest=F.valid_manifest();manifest['visual_theme']=theme();manifest['visual_theme'].update(changes);return F.MODULE.preflight_errors(manifest,F.valid_plan(),Path('/tmp/asset-plan.json'))
 def test_valid(self):self.assertEqual(self.errors(),[])
 def test_mixed(self):self.assertTrue(any('rooms_header' in x for x in self.errors(rooms_header='rooms-oriental')))
 def test_bad_hash(self):self.assertTrue(any('font_sha256' in x for x in self.errors(font_sha256='bad')))
@unittest.skipUnless(R.chrome_path(),'Chrome unavailable')
class WildBrowserTest(unittest.TestCase):
 def run_case(self,css=''):
  with tempfile.TemporaryDirectory() as folder:
   p=Path(folder);source=(ROOT/'tests/fixtures/wild-theme.html').read_text();source=source.replace('</head>','<style>'+css+'</style></head>');(p/'index.html').write_text(source);(p/'plan.json').write_text('{}');(p/'manifest.json').write_text(json.dumps({'visual_theme':theme(),'package':{},'exchange_groups':[{'id':'g1'},{'id':'g2'}]}));code=R.validate(p/'index.html',p/'plan.json',p/'manifest.json',ROOT/'references/tongdui-render-contract.json',p/'report.json');return code,json.loads((p/'report.json').read_text())
 def test_valid(self):
  code,r=self.run_case();self.assertEqual(code,0,r);self.assertTrue({'TD-WILD-TITLE-026','TD-WILD-ROOM-027','TD-WILD-ZONE1-028','TD-WILD-NOTICE-029'}.issubset(r['evaluated_rules']))
 def test_negative_styles(self):
  for css,rule in [('.wild-title-accent{opacity:1!important}','TD-WILD-TITLE-026'),('.room__name{font-family:Arial!important}','TD-WILD-ROOM-027'),('[data-exchange-group="g2"] .opener__name{font-family:Arial!important}','TD-WILD-ZONE1-028'),('.notice-list .content{font-weight:700!important}','TD-WILD-NOTICE-029')]:
   with self.subTest(rule=rule):
    code,r=self.run_case(css);self.assertNotEqual(code,0);self.assertIn(rule,{x['rule'] for x in r['errors']})
if __name__=='__main__':unittest.main()
