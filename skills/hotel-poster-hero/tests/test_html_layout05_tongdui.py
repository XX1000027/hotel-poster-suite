from unittest.mock import patch
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R.parent/'hotel-poster-full-poster/scripts'))
import poster_asset_harness as harness
import poster_render_validator as render
REGRESSION_CASES=['hero-layout05-tongdui-route-pass', 'hero-layout05-tongdui-route-mismatch-fail', 'hero-layout05-tongdui-render-pass', 'hero-layout05-tongdui-scope-fail', 'hero-layout05-tongdui-overlap-fail', 'hero-layout05-tongdui-gradient-fail']
class Hero05TongduiTests(unittest.TestCase):
 def plan(self,variant='tongdui-two-line',asset='hero-layout-05-tongdui.html',title='MOMOO茉茉海',scope='5店通兑'):
  return {'modules':[{'asset':str(R/'assets/layout-05'/asset)}],'preflight':{'hero_html':{'layout_id':'html-hero-05','mode':'html-photo','variant':variant,'visible_title':title,'scope_title':scope}}}
 @patch('hero_subject_review.validate_review', side_effect=lambda *args, **kwargs: [])
 def test_route_and_source(self, _review):
  self.assertEqual(harness.validate_html_hero_selection(self.plan()),[])
  for p in [self.plan(variant=None),self.plan(asset='hero-layout-05.html'),self.plan(scope=''),self.plan(title='bad\ntitle'),self.plan(variant='fake')]:self.assertTrue(harness.validate_html_hero_selection(p))
  with tempfile.TemporaryDirectory() as tmp:
   c=Path(tmp)/'content.json';c.write_text(json.dumps({'hero':{'title':'MOMOO茉茉海','scope_title':'8店通兑'}}));p=self.plan();p['content_contract']=str(c);self.assertTrue(harness.validate_html_hero_selection(p));c.write_text(json.dumps({'hero':{'title':'MOMOO茉茉海','scope_title':'5店通兑'}}));self.assertEqual(harness.validate_html_hero_selection(p),[])
 def test_browser(self):
  rules=[dict(r,skill='hero') for r in json.loads((R/'references/gate-contract.json').read_text())['rules'] if r['id']=='HERO-HTML-LAYOUT05-013']
  probe=render.build_probe({}, {}, rules);probe=probe[probe.index('>')+1:probe.rindex('</script>')]
  runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
  out=Path.home()/'Downloads/layout05-tongdui-validation';out.mkdir(exist_ok=True);(out/'probe.js').write_text(probe)
  r=subprocess.run([str(runtime/'bin/node'),str(R/'tests/layout05_tongdui_browser.cjs')],input=json.dumps({'output':str(out),'asset':str(R/'assets/layout-05/hero-layout-05-tongdui.html'),'playwright':str(runtime/'node_modules/playwright')}),capture_output=True,text=True,timeout=90)
  self.assertEqual(r.returncode,0,r.stderr)
if __name__=='__main__':unittest.main()
