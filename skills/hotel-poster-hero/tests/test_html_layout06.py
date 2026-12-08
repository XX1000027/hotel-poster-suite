from unittest.mock import patch
import json,subprocess,sys,unittest,re,shutil,hashlib
from pathlib import Path
H=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(H.parent/'hotel-poster-full-poster/scripts'))
import poster_render_validator as render
import poster_asset_harness as harness
REGRESSION_CASES=['hero-layout06-reference-pass','hero-layout06-title-fail','hero-layout06-price-fail','hero-layout06-overflow-fail','hero-layout06-isolation-pass','hero-layout06-recovery-pass']
OUT=Path.home()/'Downloads/layout06-integration-validation'
RULE='HERO-HTML-LAYOUT06-014'
class Hero06Tests(unittest.TestCase):
 @patch('hero_subject_review.validate_review', side_effect=lambda *args, **kwargs: [])
 def test_routes(self, _review):
  for title,valid in [('Poka Stay Akihabara',True),('Tokyo Garden House',True),('',False),('x'*101,False),('Poka\nStay',False)]:
   plan={'modules':[{'asset':str(H/'assets/layout-06/hero-layout-06.html')}],'preflight':{'hero_html':{'layout_id':'html-hero-06','mode':'html-photo','visible_title':title}}}
   self.assertEqual(not harness.validate_html_hero_selection(plan),valid,title)
 def test_browser(self):
  OUT.mkdir(exist_ok=True,parents=True)
  asset=H/'assets/layout-06';copy=OUT/'assets';shutil.copytree(asset,copy,dirs_exist_ok=True)
  rules=[dict(r,skill='hero') for r in json.loads((H/'references/gate-contract.json').read_text())['rules'] if r['id']==RULE]
  probe=render.build_probe({}, {}, rules);probe=probe[probe.index('>')+1:probe.rindex('</script>')]
  html=(asset/'hero-layout-06.html').read_text();main=re.search(r'<main\b.*?</main>',html,re.S)[0].replace('href="street.jpg"','href="assets/street.jpg"').replace('src="pig-logo.png"','src="assets/pig-logo.png"')
  fixture='<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="assets/hero-layout-06.css"><style>body{margin:0;background:#eee}.poster{width:790px;max-width:100%;background:#202820}.hero06{margin:auto}.sentinel{height:200px;margin-top:100px;background:#fff;color:#111;font:24px Arial} .sentinel svg{width:111px;height:123px}</style><div class="poster">'+main+'<section class="sentinel"><svg><text x="0" y="30">NEXT</text></svg><p>Integration boundary fixture</p></section></div><script src="assets/hero-layout-06.js"></script>'
  (OUT/'integration.html').write_text(fixture)
  js=r'''const c=JSON.parse(require('fs').readFileSync(0,'utf8')),assert=require('assert/strict'),{pathToFileURL}=require('url');
(async()=>{const b=await require(c.pw).chromium.launch({headless:true,executablePath:c.chrome,args:['--allow-file-access-from-files']});const reports=[];let errors=[];try{const p=await b.newPage({viewport:{width:790,height:1350}});p.on('pageerror',e=>errors.push(e.message));
await p.goto(pathToFileURL(c.html).href);await p.evaluate(()=>window.HeroLayout06.ready);
const original=await p.locator('.hero06').innerHTML();
async function reset(){await p.locator('.hero06').evaluate((n,s)=>n.innerHTML=s,original);await p.locator('.hero06').evaluate(n=>n.dataset.visibleTitle='Poka Stay Akihabara');}
async function check(name,pass){await p.locator('#full-poster-render-report').evaluateAll(ns=>ns.forEach(n=>n.remove()));await p.addScriptTag({content:c.probe});const report=JSON.parse(await p.locator('#full-poster-render-report').textContent());const es=report.errors.filter(e=>e.rule===c.rule);reports.push({name,expected:pass?'pass':'fail',errors:es});assert.equal(es.length===0,pass,name+JSON.stringify(es));}
await check('hero-layout06-reference-pass',true);
const resource=await p.evaluate(async()=>{const urls=[...document.querySelectorAll('image')].map(n=>n.getAttribute('href'));return await Promise.all(urls.map(url=>new Promise(resolve=>{const im=new Image();im.onload=()=>resolve({url,loaded:true,width:im.naturalWidth});im.onerror=()=>resolve({url,loaded:false});im.src=url;})))});assert.ok(resource.every(x=>x.loaded));
await p.locator('.hero06').evaluate(n=>n.dataset.visibleTitle='Wrong');await check('hero-layout06-title-fail',false);await reset();
await p.locator('[data-slot="price"]').evaluate(n=>n.setAttribute('font-size','36'));await check('hero-layout06-price-fail',false);await reset();
await p.locator('[data-slot="price-bar"] path').first().evaluate(n=>n.setAttribute('d','M0 0H150V49H0Z'));await check('black-width-fail',false);await reset();
await p.locator('[data-slot="price-bar"]').evaluate(n=>n.append(n.querySelector('path')));await check('underlay-order-fail',false);await reset();
await p.locator('[data-slot="price"]').evaluate(n=>n.textContent='123456789');await check('hero-layout06-overflow-fail',false);await reset();
await p.locator('[data-slot="highlight-1"]').evaluate(n=>n.textContent='这是一条超长亮点');await check('highlight-overflow-fail',false);await reset();
await p.locator('[data-slot="title"] tspan').first().evaluate(n=>n.textContent='A very very very long title');await check('title-overflow-fail',false);await reset();
await p.locator('[data-slot="photo"]').evaluate(n=>n.remove());await check('photo-missing-fail',false);await reset();
await p.locator('[data-slot="highlight-3"]').evaluate(n=>n.parentElement.remove());await p.locator('.hero06').evaluate(async n=>{n.dataset.highlightCount='1';await HeroLayout06.fit(n)});await check('one-highlight-pass',true);await reset();await p.locator('.hero06').evaluate(n=>n.dataset.highlightCount='2');
await p.locator('[data-slot="price"]').evaluate(n=>n.textContent='600');await p.locator('[data-slot="duration"]').evaluate(n=>n.textContent='2晚');await p.locator('.hero06').evaluate(n=>HeroLayout06.fit(n));await check('adaptive-short-price-pass',true);await reset();
await p.locator('[data-slot="price-bar"] path').last().evaluate(n=>n.style.fill='#8b5438');await check('theme-price-pass',true);await reset();
await p.locator('.hero06').evaluate(n=>n.style.maxWidth='750px');await check('narrow-hero-fail',false);await p.locator('.hero06').evaluate(n=>n.style.maxWidth='');
await check('hero-layout06-recovery-pass',true);
const external=await p.locator('.sentinel svg').boundingBox();assert.equal(external.width,111);assert.equal(external.height,123);assert.equal(await p.locator('.sentinel').evaluate(n=>getComputedStyle(n).fontSize),'24px');await check('hero-layout06-isolation-pass',true);
await p.locator('#full-poster-render-report').evaluateAll(ns=>ns.forEach(n=>n.remove()));await p.screenshot({path:c.out+'/integration.png',fullPage:true});
await p.setViewportSize({width:375,height:1000});await check('narrow-pass',true);await p.locator('#full-poster-render-report').evaluateAll(ns=>ns.forEach(n=>n.remove()));assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=375));
assert.equal(errors.length,0);require('fs').writeFileSync(c.out+'/report.json',JSON.stringify({status:'passed',scope:'registered routing + actual shared full-poster render probe + isolated 790px assembly and 375px viewport; not a production five-module poster',checks:reports,resources:resource,runtimeErrors:errors},null,2));console.log(reports.length+' browser cases passed');}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});'''
  runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
  r=subprocess.run([str(runtime/'bin/node'),'-e',js],input=json.dumps({'html':str(OUT/'integration.html'),'out':str(OUT),'probe':probe,'pw':str(runtime/'node_modules/playwright'),'chrome':'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','rule':RULE}),text=True,capture_output=True,timeout=90)
  self.assertEqual(r.returncode,0,r.stdout+r.stderr);print(r.stdout)
if __name__=='__main__':unittest.main()
