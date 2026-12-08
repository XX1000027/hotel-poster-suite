import json, os, subprocess, sys, tempfile, unittest
from unittest.mock import patch
from pathlib import Path
H=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(H.parent/'hotel-poster-full-poster/scripts'))
import poster_asset_harness as harness
import poster_render_validator as render
REGRESSION_CASES=['hero-layout02-two-pass','hero-layout02-three-pass','hero-layout02-horizontal-fail','hero-layout02-gap-fail','hero-layout02-scale-fail','hero-layout02-highlights-fail']
class Hero02Tests(unittest.TestCase):
 @patch('hero_subject_review.validate_review', side_effect=lambda *args, **kwargs: [])
 def test_semantic_title_slots(self, _review):
  # A long source name must not disqualify an approved three-character title.
  with tempfile.TemporaryDirectory() as tmp:
   contract=Path(tmp)/'content.json'
   contract.write_text(json.dumps({'full_hotel_name':'云中径·西湖森隐酒店','hero':{'title':'云中径','middle_text':'西湖森隐酒店'}}))
   config={'layout_id':'html-hero-02','mode':'html-photo','visible_title':'云中径','variant':'three-character','middle_text':'西湖森隐酒店'}
   plan={'content_contract':str(contract),'modules':[{'asset':str(H/'assets/layout-02/hero-layout-02.html')}],'preflight':{'hero_html':config}}
   self.assertEqual(harness.validate_html_hero_selection(plan),[])
   config['middle_text']='不同酒店'
   self.assertTrue(any('middle_text' in e for e in harness.validate_html_hero_selection(plan)))
   config['middle_text']='西湖森隐酒店'
   config['visible_title']='云中'
   config['variant']='two-character'
   self.assertTrue(any('content-contract.hero.title' in e for e in harness.validate_html_hero_selection(plan)))
 @patch('hero_subject_review.validate_review', side_effect=lambda *args, **kwargs: [])
 def test_routes(self, _review):
  for title,variant,valid in [('元所','two-character',True),('云山居','three-character',True),('云山居','two-character',False),('四字标题','three-character',False)]:
   p={'modules':[{'asset':str(H/'assets/layout-02/hero-layout-02.html')}],'preflight':{'hero_html':{'layout_id':'html-hero-02','mode':'html-photo','visible_title':title,'variant':variant}}}
   self.assertEqual(not harness.validate_html_hero_selection(p),valid)
 def test_browser(self):
  rules=[dict(r,skill='hero') for r in json.loads((H/'references/gate-contract.json').read_text())['rules'] if r['id']=='HERO-HTML-LAYOUT02-010']
  probe=render.build_probe({}, {}, rules);probe=probe[probe.index('>')+1:probe.rindex('</script>')]
  runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
  js=r'''const c=JSON.parse(require('fs').readFileSync(0,'utf8')),assert=require('assert/strict'),{pathToFileURL}=require('url');
(async()=>{const b=await require(c.pw).chromium.launch({headless:true,executablePath:c.chrome,args:['--allow-file-access-from-files']});try{const p=await b.newPage({viewport:{width:790,height:930}});let count=0;
for(const mode of ['two','three','horizontal','gap','offset','scale','highlights']){
 await p.goto(pathToFileURL(c.root+(mode==='two'?'/hero-layout-02.html':'/hero-layout-02-three.html')).href);await p.waitForFunction(()=>document.documentElement.dataset.ready==='true');
 if(mode==='horizontal')await p.locator('.character.first').evaluate(n=>n.style.flexDirection='row');
 if(mode==='gap')await p.locator('.character.last').evaluate(n=>n.style.transform='translateY(90px)');
 if(mode==='scale')await p.locator('.title-group').evaluate(n=>n.style.transform='translateY(-50px) scale(1)');
 if(mode==='highlights')await p.locator('.highlights').evaluate(n=>n.style.top='862px');
 if(mode==='offset')await p.locator('.title-group').evaluate(n=>n.style.transform='translateY(10px)');
 await p.addScriptTag({content:c.probe});const result=JSON.parse(await p.locator('#full-poster-render-report').textContent());const errors=result.errors.filter(e=>e.rule==='HERO-HTML-LAYOUT02-010');assert.equal(errors.length===0,['two','three'].includes(mode),mode+JSON.stringify(errors));count++;
}
for(const filename of ['hero-layout-02.html','hero-layout-02-three.html']){
 await p.goto(pathToFileURL(c.root+'/'+filename).href);await p.waitForFunction(()=>document.documentElement.dataset.ready==='true');
 for(const texts of [['短句','三个字','中间更长一些'],['短句','三个字','完整权益'.repeat(30)],['恢复正常','恢复文案','中间五个字']]){
 const state=await p.locator('.highlights').evaluate((g,texts)=>{
 [...g.children].forEach((n,i)=>{n.querySelector('.cn').textContent=texts[i];n.querySelector('.en').textContent='translation-'+i});
 window.HeroLayout02.fitHighlights();
 const root=g.getBoundingClientRect();return {review:g.dataset.needsReview,center:(root.left+root.right)/2,items:[...g.children].map(n=>{const r=n.getBoundingClientRect(),cn=n.querySelector('.cn');return {text:cn.textContent,en:n.querySelector('.en').textContent,width:r.width,center:(r.left+r.right)/2,wrap:getComputedStyle(cn).whiteSpace}})};
 },texts);
 assert(Math.abs(state.items[0].width-state.items[2].width)<1);
 assert(Math.abs(state.items[1].center-state.center)<1);
 assert(state.items.every(n=>n.wrap==='nowrap'));
 state.items.forEach(n=>assert.equal(n.en,'translation-'+texts.indexOf(n.text)));
 assert.equal(state.review==='highlight-overflow',texts[2].length>50);
 count++;
 }
}
await p.goto(pathToFileURL(c.root+'/hero-layout-02-three.html').href);await p.waitForFunction(()=>document.documentElement.dataset.ready==='true');console.log(JSON.stringify({checks:count,status:'passed'}));}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});'''
  result=subprocess.run([str(runtime/'bin/node'),'-e',js],input=json.dumps({'root':str(H/'assets/layout-02'),'preview':'/__HOTEL_POSTER_SUITE__/home/Downloads/hero-layout-02-draft/three-character-check.png','probe':probe,'pw':str(runtime/'node_modules/playwright'),'chrome':'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}),text=True,capture_output=True,timeout=60)
  self.assertEqual(result.returncode,0,result.stderr);print(result.stdout)
if __name__=='__main__':unittest.main()
