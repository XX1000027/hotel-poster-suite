from unittest.mock import patch
import tempfile, json, subprocess, sys, unittest
from pathlib import Path
H=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(H.parent/'hotel-poster-full-poster/scripts'))
import poster_render_validator as render
import poster_asset_harness as harness
REGRESSION_CASES=['hero-layout05-reference-pass','hero-layout05-reuse-pass','hero-layout05-invalid-title-fail','hero-layout05-overflow-fail','hero-layout05-recovery-pass','hero-layout05-isolation-pass']
class Hero05Tests(unittest.TestCase):
 def test_highlight_vertical_baselines(self):
  import re
  expected={'hero-layout-05.html':737,'hero-layout-05-long-name.html':737,'hero-layout-05-tongdui.html':829}
  for filename,y in expected.items():
   source=(H/'assets/layout-05'/filename).read_text()
   group=re.search(r'<g id="编组"[^>]*transform="translate\(74, (\d+)\)"',source)
   self.assertIsNotNone(group,filename)
   self.assertEqual(int(group.group(1)),y,filename)

 @patch('hero_subject_review.validate_review', side_effect=lambda *args, **kwargs: [])
 def test_routes(self, _review):
  for title,valid in [('叙旧山海事',True),('未迟·山下四时',True),('目涯孤原山居所',True),('四字标题',False),('未迟·山下',False),('·山下四时春',False)]:
   plan={'modules':[{'asset':str(H/'assets/layout-05/hero-layout-05.html')}],'preflight':{'hero_html':{'layout_id':'html-hero-05','mode':'html-photo','visible_title':title}}}
   self.assertEqual(not harness.validate_html_hero_selection(plan),valid,title)
 def test_browser(self):
  rules=[dict(r,skill='hero') for r in json.loads((H/'references/gate-contract.json').read_text())['rules'] if r['id']=='HERO-HTML-LAYOUT05-013']
  probe=render.build_probe({}, {}, rules);probe=probe[probe.index('>')+1:probe.rindex('</script>')]
  runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
  js=r'''const c=JSON.parse(require('fs').readFileSync(0,'utf8')),assert=require('assert/strict'),{pathToFileURL}=require('url');
(async()=>{const b=await require(c.pw).chromium.launch({headless:true,executablePath:c.chrome,args:['--allow-file-access-from-files']});const reports=[];try{const p=await b.newPage({viewport:{width:750,height:900}});let errors=[];p.on('pageerror',e=>errors.push(e.message));
await p.goto(pathToFileURL(c.root+'/hero-layout-05.html').href);await p.waitForFunction(()=>document.querySelector('.hero').dataset.ready==='true');
async function check(name,pass){await p.locator('#full-poster-render-report').evaluateAll(ns=>ns.forEach(n=>n.remove()));await p.addScriptTag({content:c.probe});const report=JSON.parse(await p.locator('#full-poster-render-report').textContent());const errors=report.errors.filter(e=>e.rule==='HERO-HTML-LAYOUT05-013');reports.push({name,errors});assert.equal(errors.length===0,pass,name+JSON.stringify(errors));}
await check('reference',true);
for(const title of ['叙旧山海事','目涯孤原山居所','春山听雨望云栖山居']){await p.evaluate(t=>document.querySelector('.hero').layout05.setTitle(t),title);await check('title-'+title,true);}
await p.evaluate(()=>{const h=document.querySelector('.hero');h.layout05.setTitle('未迟·山下四时');h.querySelector('[id="888"] tspan').textContent='128888';h.querySelector('[id="广东·惠州"] tspan').textContent='黑龙江·齐齐哈尔';h.layout05.refresh()});await check('price-address',true);
const measure=()=>p.evaluate(()=>{const h=document.querySelector('.hero');const ens=[...h.querySelectorAll('.highlight-en')].sort((a,b)=>a.getBoundingClientRect().left-b.getBoundingClientRect().left);return {transforms:[...h.querySelectorAll('g[transform]')].map(n=>n.getAttribute('transform')),boxes:ens.map(n=>{let a=n.getBoundingClientRect(),b=n.previousElementSibling.getBoundingClientRect();return {en:(a.left+a.right)/2,cn:(b.left+b.right)/2}})}});
const before=await measure();for(let i=0;i<20;i++)await p.evaluate(()=>document.querySelector('.hero').layout05.refresh());assert.deepEqual(await measure(),before,'refresh must be idempotent');before.boxes.forEach(b=>assert.ok(Math.abs(b.en-b.cn)<1));await check('repeat-20',true);
await p.evaluate(()=>document.querySelector('.hero').dataset.visibleTitle='四字标题');await check('invalid-title',false);
await p.evaluate(()=>document.querySelector('.hero').layout05.setTitle('超长标题'.repeat(10)));await check('title-overflow',false);
await p.evaluate(()=>{const h=document.querySelector('.hero');h.layout05.setTitle('未迟·山下四时');h.querySelector('.highlight-en').previousElementSibling.querySelector('tspan').textContent='（非常非常长的双人下午茶套餐体验权益）';h.layout05.refresh()});await check('highlight-overflow',false);
await p.evaluate(()=>{const h=document.querySelector('.hero');for(const en of h.querySelectorAll('.highlight-en'))en.previousElementSibling.querySelector('tspan').textContent='（短句）';h.layout05.refresh()});await check('recovery',true);
await p.setViewportSize({width:375,height:800});await p.waitForTimeout(100);assert.ok(await p.locator('.hero').evaluate(n=>n.getBoundingClientRect().width<=375.1));await check('narrow',true);
await p.evaluate(()=>{const sibling=document.createElement('section');sibling.className='hero';sibling.id='integration-sibling';sibling.innerHTML='<svg width="111" height="123"><text id="888">EXTERNAL</text><text class="highlight-en">EXTERNAL</text></svg>';document.body.prepend(sibling);document.querySelector('[data-html-hero-layout]').layout05.refresh()});await check('isolation',true);assert.equal((await p.locator('#integration-sibling').innerText()).replace(/\s/g,''),'EXTERNALEXTERNAL');assert.equal(await p.locator('#integration-sibling svg').getAttribute('width'),'111');assert.equal(errors.length,0,errors.join('\n'));
require('fs').mkdirSync(require('path').dirname(c.report),{recursive:true});require('fs').writeFileSync(c.report,JSON.stringify({status:'passed',checks:reports,scope:'Template runtime and render validator; not full-poster PNG delivery'},null,2));console.log('Layout05: '+reports.length+' browser cases passed');}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});'''
  r=subprocess.run([str(runtime/'bin/node'),'-e',js],input=json.dumps({'root':str(H/'assets/layout-05'),'probe':probe,'pw':str(runtime/'node_modules/playwright'),'chrome':'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','report':str(Path(tempfile.gettempdir())/'hotel-poster-tests'/('test_html_layout05.py.json'))}),text=True,capture_output=True,timeout=60)
  self.assertEqual(r.returncode,0,r.stderr);print(r.stdout)
from test_html_layout05_tongdui import Hero05TongduiTests
REGRESSION_CASES += ['hero-layout05-tongdui-route-pass', 'hero-layout05-tongdui-route-mismatch-fail', 'hero-layout05-tongdui-render-pass', 'hero-layout05-tongdui-scope-fail', 'hero-layout05-tongdui-overlap-fail', 'hero-layout05-tongdui-gradient-fail']
if __name__=='__main__':unittest.main()
