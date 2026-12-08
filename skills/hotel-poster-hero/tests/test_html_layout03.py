from unittest.mock import patch
import json, os, subprocess, sys, unittest
from pathlib import Path
H=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(H.parent/'hotel-poster-full-poster/scripts'))
import poster_asset_harness as harness
import poster_render_validator as render
REGRESSION_CASES=['hero-layout03-four-pass','hero-layout03-five-pass','hero-layout03-missing-title-fail','hero-layout03-count-fail']
class Hero03Tests(unittest.TestCase):
 @patch('hero_subject_review.validate_review', side_effect=lambda *args, **kwargs: [])
 def test_routes(self, _review):
  for title,variant,asset,valid in [('江左凤凰','four-character','hero-layout-03.html',True),('叙旧山海事','five-character','hero-layout-03-five.html',True),('叙旧山海事','four-character','hero-layout-03.html',False)]:
   plan={'modules':[{'asset':str(H/'assets/layout-03'/asset)}],'preflight':{'hero_html':{'layout_id':'html-hero-03','mode':'html-photo','visible_title':title,'variant':variant}}}
   self.assertEqual(not harness.validate_html_hero_selection(plan),valid)
 def test_browser(self):
  rules=[dict(r,skill='hero') for r in json.loads((H/'references/gate-contract.json').read_text())['rules'] if r['id']=='HERO-HTML-LAYOUT03-011']
  probe=render.build_probe({}, {}, rules);probe=probe[probe.index('>')+1:probe.rindex('</script>')]
  runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
  js=r'''const c=JSON.parse(require('fs').readFileSync(0,'utf8')),assert=require('assert/strict'),{pathToFileURL}=require('url');
(async()=>{const b=await require(c.pw).chromium.launch({headless:true,executablePath:c.chrome,args:['--allow-file-access-from-files']});try{const p=await b.newPage({viewport:{width:790,height:930}});let count=0;
for(const mode of ['four','five','missing','count']){
 await p.goto(pathToFileURL(c.root+(mode==='four'?'/hero-layout-03.html':'/hero-layout-03-five.html')).href);await p.waitForFunction(()=>document.documentElement.dataset.ready==='true');
 if(mode==='missing')await p.locator('.title > svg').evaluate(n=>n.remove());
 if(mode==='count')await p.locator('.hero').evaluate(n=>n.dataset.titleCount='4');
 await p.addScriptTag({content:c.probe});const result=JSON.parse(await p.locator('#full-poster-render-report').textContent());const errors=result.errors.filter(e=>e.rule==='HERO-HTML-LAYOUT03-011');assert.equal(errors.length===0,['four','five'].includes(mode),mode+JSON.stringify(errors));count++;
}
for(const file of ['hero-layout-03.html','hero-layout-03-five.html','hero-layout-03-single.html']){
 await p.goto(pathToFileURL(c.root+'/'+file).href);await p.waitForFunction(()=>document.documentElement.dataset.ready==='true');
 for(const subject of ['architecture','landscape','person']){
  const result=await p.locator('.hero').evaluate((h,subject)=>{h.dataset.photoSubject=subject;return {curve:getComputedStyle(h.querySelector('.title svg > path[id="形状"]')).display,divider:getComputedStyle(h.querySelector('.offer-rule')).display}},subject);
  assert.equal(result.curve==='none',subject!=='person');assert.notEqual(result.divider,'none');count++;
 }
 const hidden=await p.locator('.hero').evaluate(h=>{h.dataset.heroCurve='hidden';return getComputedStyle(h.querySelector('.title svg > path[id="形状"]')).display});assert.equal(hidden,'none');count++;
}
await p.goto(pathToFileURL(c.root+'/hero-layout-03.html').href);await p.waitForFunction(()=>document.documentElement.dataset.ready==='true');
const reduced=await p.evaluate(async()=>{
 document.getElementById('text-highlights03-25').remove();document.getElementById('oriental-esthetics').remove();
 document.querySelector('#text-highlights03-27 tspan').textContent='这是较长的权益';document.querySelector('#scenic-area tspan').textContent='LONG';
 document.querySelector('#text-highlights03-29 tspan').textContent='短句';document.querySelector('#no-markup tspan').textContent='SHORT';
 await HeroLayout03.refreshHighlights();
 return ['text-highlights03-27','scenic-area','text-highlights03-29','no-markup'].map(id=>document.querySelector('#'+id+' tspan').textContent);
});assert.deepEqual(reduced,['短句','SHORT','这是较长的权益','LONG']);count++;
await p.evaluate(async()=>{document.querySelector('.hero__logo-flat').remove();document.querySelector('.hero').dataset.storeMode='single';await HeroLayout03.refreshHighlights()});count++;
await p.goto(pathToFileURL(c.root+'/hero-layout-03-five.html').href);await p.waitForFunction(()=>document.documentElement.dataset.ready==='true');await p.screenshot({path:c.preview});console.log(JSON.stringify({checks:count,status:'passed'}));}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});'''
  result=subprocess.run([str(runtime/'bin/node'),'-e',js],input=json.dumps({'root':str(H/'assets/layout-03'),'preview':'/__HOTEL_POSTER_SUITE__/home/Downloads/hero-layout-03/five-check.png','probe':probe,'pw':str(runtime/'node_modules/playwright'),'chrome':'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}),text=True,capture_output=True,timeout=60)
  self.assertEqual(result.returncode,0,result.stderr);print(result.stdout)
if __name__=='__main__':unittest.main()
