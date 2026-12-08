from unittest.mock import patch
import json,subprocess,sys,unittest
from pathlib import Path
H=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(H.parent/'hotel-poster-full-poster/scripts'))
import poster_asset_harness as harness
import poster_render_validator as render
class LongNameTests(unittest.TestCase):
 def test_names(self):
  sys.path.insert(0,str(H.parent/'touring-hero/scripts'))
  from validate_hero_prompt import validate_title_selection
  for full,name,ok in [('腾冲隐世高黎贡温泉疗愈庄园','隐世高黎贡温泉疗愈庄园',True),('腾冲隐世高黎贡温泉疗愈庄园','隐世高黎贡',False),('山间设计师民宿','山间',True)]:
   self.assertEqual(not validate_title_selection({'full_hotel_name':full,'artistic_name':name,'visible_title':name}),ok)

 @patch('hero_subject_review.validate_review', side_effect=lambda *args, **kwargs: [])
 def test_route(self, _review):
  p={'modules':[{'asset':str(H/'assets/layout-05/hero-layout-05-long-name.html')}],'preflight':{'hero_html':{'mode':'html-photo','layout_id':'html-hero-05','variant':'long-name-two-line','visible_title':'隐世高黎贡温泉疗愈庄园','title_lines':['隐世高黎贡','温泉疗愈庄园']}}}
  self.assertEqual(harness.validate_html_hero_selection(p),[])
  p['preflight']['hero_html']['title_lines']=['隐世高黎贡','庄园'];self.assertTrue(harness.validate_html_hero_selection(p))
 def test_browser(self):
  rules=[dict(r,skill='hero') for r in json.loads((H/'references/gate-contract.json').read_text())['rules'] if r['id']=='HERO-HTML-LAYOUT05-013']
  probe=render.build_probe({}, {}, rules);probe=probe[probe.index('>')+1:probe.rindex('</script>')]
  js='''const c=JSON.parse(require('fs').readFileSync(0,'utf8')),assert=require('assert/strict');(async()=>{const b=await require(c.pw).chromium.launch({headless:true,executablePath:c.chrome});try{const p=await b.newPage();await p.goto(require('url').pathToFileURL(c.asset).href);await p.waitForFunction(()=>document.querySelector('.hero').dataset.ready==='true');async function check(pass){await p.locator('#full-poster-render-report').evaluateAll(ns=>ns.forEach(n=>n.remove()));await p.addScriptTag({content:c.probe});const r=JSON.parse(await p.locator('#full-poster-render-report').textContent());const e=r.errors.filter(e=>e.rule==='HERO-HTML-LAYOUT05-013');assert.equal(e.length===0,pass,JSON.stringify(e));}await check(true);await p.evaluate(()=>document.querySelector('[data-title-line="2"]').style.fontWeight='400');await check(false);await p.evaluate(()=>{document.querySelector('[data-title-line="2"]').style.fontWeight='';document.querySelector('.hero').layout05.setTitleLines(['隐世高黎贡','温泉疗愈庄园']);});await check(true);await p.setViewportSize({width:375,height:900});await p.evaluate(()=>document.querySelector('.hero').layout05.refresh());await check(true);console.log('two-line render, mismatched-weight negative, recovery, mobile: passed');}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});'''
  r=subprocess.run(['node','-e',js],input=json.dumps({'asset':str(H/'assets/layout-05/hero-layout-05-long-name.html'),'probe':probe,'pw':str(Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright'),'chrome':'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}),text=True,capture_output=True,timeout=60)
  self.assertEqual(r.returncode,0,r.stderr);print(r.stdout)
if __name__=='__main__':unittest.main()
