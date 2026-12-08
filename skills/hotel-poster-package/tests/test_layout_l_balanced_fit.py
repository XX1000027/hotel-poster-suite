"""Behavioral regression for bounded Layout L typography and production gate."""
import importlib.util,json,os,subprocess,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
# package-l-balanced-pass, package-l-overflow-fail, package-l-runtime-missing-fail
class FitTests(unittest.TestCase):
 def test_runtime_and_browser(self):
  spec=importlib.util.spec_from_file_location('v',ROOT/'scripts/validate_package_html.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
  assets=[ROOT/'assets/package-L-p10-single-price-roomlist.html',ROOT/'assets/oriental/package-L-oriental.html']
  for p in assets:
   self.assertEqual(v.package_l_runtime_errors(p.read_text(),p),[])
   self.assertTrue(v.package_l_runtime_errors(p.read_text().replace('package-l-room-fit.js','missing.js'),p))
  sys.path.insert(0,str(ROOT.parent/'hotel-poster-full-poster/scripts'));import poster_render_validator as render
  rules=[dict(r,skill='package') for r in json.loads((ROOT/'references/gate-contract.json').read_text())['rules'] if r['id']=='PACKAGE-L-ROOM-FIT-035']
  probe=render.build_probe({}, {}, rules);probe=probe[probe.index('>')+1:probe.rindex('</script>')]
  script=r'''
const fs=require('fs'),assert=require('assert/strict'),{pathToFileURL}=require('url');const c=JSON.parse(fs.readFileSync(0,'utf8'));
(async()=>{const b=await require(c.pw).chromium.launch({headless:true,executablePath:c.chrome});try{const page=await b.newPage();let checks=0;
await page.addInitScript(()=>{window.fitObservers=[];for(const key of ['MutationObserver','ResizeObserver']){const Native=window[key];window[key]=class extends Native{constructor(cb){super(cb);window.fitObservers.push(this)}}}});
for(const file of c.assets){await page.goto(pathToFileURL(file).href);await page.evaluate(()=>document.fonts.ready);await page.waitForFunction(()=>!!window.PackageLRoomFit);
const set=async arr=>page.evaluate(arr=>{const p=document.querySelector('.single-price-roomlist__rooms p');p.innerHTML=arr.map(t=>'<span data-room-name>'+t+'</span>').join('<br>');window.PackageLRoomFit.run()},arr);
const gate=async()=>{await page.locator('#full-poster-render-report').evaluateAll(ns=>ns.forEach(n=>n.remove()));await page.addScriptTag({content:c.probe});return page.locator('#full-poster-render-report').evaluate(n=>JSON.parse(n.textContent).errors.filter(e=>e.rule==='PACKAGE-L-ROOM-FIT-035'));};
const size=()=>page.locator('.single-price-roomlist__rooms p').evaluate(n=>parseFloat(getComputedStyle(n).fontSize));
await set(['拉朵·神山望庐观景大床房','拉朵·藏垣望山观景双床房','哲本·藏韵山居静馨大床房']);assert.equal(await size(),28);assert.equal((await gate()).length,0);checks++;
await set(['山'.repeat(18)]);assert.equal(await size(),24);assert.equal((await gate()).length,0);checks++;
await set(['山'.repeat(25)]);assert.ok((await gate()).length);checks++;
await set(['大床房','双床房','套房','山景房']);assert.ok((await gate()).length);checks++;
await set(['短名称']);assert.equal(await size(),28);assert.equal((await gate()).length,0);checks++;
await page.evaluate(async()=>{window.fitObservers.forEach(o=>o.disconnect());await new Promise(requestAnimationFrame);await new Promise(requestAnimationFrame);document.querySelector('.single-price-roomlist__rooms p').style.fontSize='32px'});assert.ok((await gate()).length);checks++;
}console.log(JSON.stringify({status:'passed',checks}));}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});
'''
  runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node';r=subprocess.run([str(runtime/'bin/node'),'-e',script],input=json.dumps({'assets':list(map(str,assets)),'probe':probe,'pw':str(runtime/'node_modules/playwright'),'chrome':'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}),text=True,capture_output=True,timeout=90)
  self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['checks'],12)
if __name__=='__main__':unittest.main()
