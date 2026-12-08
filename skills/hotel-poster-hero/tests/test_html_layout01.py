from unittest.mock import patch
import importlib.util,json,os,subprocess,sys,unittest
from pathlib import Path
H=Path(__file__).resolve().parents[1];F=H.parent/'hotel-poster-full-poster'
sys.path.insert(0,str(F/'scripts'))
import poster_asset_harness as harness
import poster_render_validator as render
REGRESSION_CASES=['hero-html-active-pass','hero-html-historical-fail','hero-html-historical-authorized-pass','hero-layout01-pass','hero-layout01-title-overlap-fail','hero-layout01-price-misalignment-fail']
class HeroTests(unittest.TestCase):
 @patch('hero_subject_review.validate_review', side_effect=lambda *args, **kwargs: [])
 def test_routes(self, _review):
  registry=json.loads((H/'assets/layout-registry.json').read_text());self.assertEqual([a['id'] for a in registry['active']],['html-hero-01','html-hero-02','html-hero-03','html-hero-04','html-hero-05','html-hero-06','html-hero-07','html-hero-08'])
  plan={'modules':[{'asset':str(H/registry['active'][0]['asset'])}],'preflight':{'hero_html':{'layout_id':'html-hero-01','mode':'html-photo','visible_title':'目涯·孤原'}}}
  self.assertEqual(harness.validate_html_hero_selection(plan),[])
  plan['modules'][0]['asset']=str(H/registry['historical'][0]['asset']);plan['preflight']={};self.assertTrue(harness.validate_html_hero_selection(plan))
  plan['preflight']={'hero_html':{'historical_authorization':{'source':'user-current-turn','quote':'复刻旧A'}}};self.assertEqual(harness.validate_html_hero_selection(plan),[])
  self.assertTrue(all((H/x['asset']).is_file() and x['automatic_selection'] is False for x in registry['historical']))
 @patch('hero_subject_review.validate_review', side_effect=lambda *args, **kwargs: [])
 def test_title_count(self, _review):
  # hero-title-four-pass; hero-title-dot-pass; hero-title-other-length-fail; hero-title-wrong-dot-fail
  for title,valid in [('明训别院',True),('目涯·孤原',True),('目涯',False),('一二三四五',False),('目·涯孤原',False),('目涯•孤原',False)]:
   p={'modules':[{'asset':str(H/'assets/layout-01/hero-layout-01.html')}],'preflight':{'hero_html':{'layout_id':'html-hero-01','mode':'html-photo','visible_title':title}}}
   with self.subTest(title=title):self.assertEqual(not harness.validate_html_hero_selection(p),valid)
 def test_layout_geometry(self):
  rules=[dict(r,skill='hero') for r in json.loads((H/'references/gate-contract.json').read_text())['rules'] if r['id'] in ['HERO-HTML-LAYOUT01-007','HERO-HTML-HIGHLIGHT-ORDER-009']]
  probe=render.build_probe({}, {}, rules);probe=probe[probe.index('>')+1:probe.rindex('</script>')]
  runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
  js=r'''
const c=JSON.parse(require('fs').readFileSync(0,'utf8')),assert=require('assert/strict'),{pathToFileURL}=require('url');
(async()=>{const b=await require(c.pw).chromium.launch({headless:true,executablePath:c.chrome,args:['--allow-file-access-from-files']});try{const p=await b.newPage({viewport:{width:1000,height:1100}});let count=0;
for(const mode of ['good','title-overlap','price','rules','subtitle','runtime','order']){
 await p.goto(pathToFileURL(c.asset).href);await p.waitForFunction(()=>document.documentElement.dataset.heroReady==='true');
 if(mode==='title-overlap')await p.locator('.title-dot').evaluate(n=>n.style.marginLeft='-80px');
 if(mode==='price')await p.locator('.hero__price strong').evaluate(n=>n.style.transform='translateY(14px)');
 if(mode==='rules')await p.locator('.hero').evaluate(n=>n.style.setProperty('--rule','#ff0000'));
 if(mode==='subtitle')await p.locator('.hero__highlight-en').first().evaluate(n=>n.style.opacity='1');
 // hero-highlight-symmetric-pass; hero-highlight-asymmetric-fail
 if(mode==='order')await p.locator('.hero__highlights').evaluate(n=>n.prepend(n.children[1]));
 if(mode==='runtime')await p.evaluate(()=>delete document.documentElement.dataset.heroReady);
 await p.addScriptTag({content:c.probe});const result=JSON.parse(await p.locator('#full-poster-render-report').textContent());const errors=result.errors.filter(e=>['HERO-HTML-LAYOUT01-007','HERO-HTML-HIGHLIGHT-ORDER-009'].includes(e.rule));assert.equal(errors.length===0,mode==='good',mode+JSON.stringify(errors));count++;
}
// hero-highlight-pair-preserved-pass: exercise regrouping with all-different and equal counts.
for(const texts of [['五个字亮点','四字亮点','权益内容'],['短句','这里五个字','三个字'],['四字亮点','权益内容','开业大促']]){
 await p.goto(pathToFileURL(c.asset).href);await p.waitForFunction(()=>document.documentElement.dataset.heroReady==='true');
 const result=await p.locator('.hero__highlights').evaluate((g,ts)=>{[...g.children].forEach((n,i)=>{n.querySelector('.hero__highlight-cn').textContent=ts[i];n.querySelector('.hero__highlight-en').textContent='en-'+i});window.HeroLayout01.orderHighlights(g);return [...g.children].map(n=>[n.querySelector('.hero__highlight-cn').textContent,n.querySelector('.hero__highlight-en').textContent])},texts);
 const sizes=result.map(x=>x[0].length);assert.equal(Math.abs(sizes[0]-sizes[2]),Math.min(Math.abs(sizes[0]-sizes[1]),Math.abs(sizes[0]-sizes[2]),Math.abs(sizes[1]-sizes[2])));result.forEach(x=>assert.equal(x[1],'en-'+texts.indexOf(x[0])));count++;
}
// Re-run the shared runtime after replacing copy: retain single-line Chinese,
// report impossible lengths, preserve paired translations and centered columns.
for(const oversized of [false,true]){
 await p.goto(pathToFileURL(c.asset).href);await p.waitForFunction(()=>document.documentElement.dataset.heroReady==='true');
 await p.locator('.hero__highlights').evaluate((g,long)=>{g.querySelector('.hero__highlight-cn').textContent=long?'完整权益文案'.repeat(15):'完整权益';delete document.documentElement.dataset.heroReady},oversized);
 await p.addScriptTag({path:require('path').join(require('path').dirname(c.asset),'hero-layout-01.js')});
 await p.waitForFunction(()=>document.documentElement.dataset.heroReady==='true');
 const state=await p.locator('.hero__highlights').evaluate(g=>({review:g.dataset.needsReview,items:[...g.children].map(n=>{const c=n.querySelector('.hero__highlight-cn');return {wrap:getComputedStyle(c).whiteSpace,size:parseFloat(getComputedStyle(c).fontSize),text:c.textContent}})}));
 assert(state.items.every(n=>n.wrap==='nowrap'&&n.size>=28));
 assert.equal(state.review==='highlight-overflow',oversized);
 if(oversized)assert(state.items.some(n=>n.text==='完整权益文案'.repeat(15)));
 count++;
}
console.log(JSON.stringify({checks:count,status:'passed'}));}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});
'''
  result=subprocess.run([str(runtime/'bin/node'),'-e',js],input=json.dumps({'asset':str(H/'assets/layout-01/hero-layout-01.html'),'probe':probe,'pw':str(runtime/'node_modules/playwright'),'chrome':os.environ.get('CHROME_PATH','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')}),text=True,capture_output=True,timeout=60)
  self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(json.loads(result.stdout)['checks'],12)
if __name__=='__main__':unittest.main()
