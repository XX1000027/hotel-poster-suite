"""Real browser coverage of both A families and production independent fit gate."""
import importlib.util,json,os,re,subprocess,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
S=ROOT.parent
sys.path.insert(0,str(S/'hotel-poster-full-poster/scripts'))
import poster_render_validator as render
spec=importlib.util.spec_from_file_location('package_html',ROOT/'scripts/validate_package_html.py');validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)
REGRESSION_CASES=['package-a-fit-short-pass','package-a-fit-long-pass','package-a-fit-overflow-fail','package-a-fit-runtime-missing-fail']
class FitTests(unittest.TestCase):
 def test_runtime_preserved(self):
  for rel in ['assets/package-A-yuemushan.html','assets/oriental/package-A-oriental.html']:
   path=ROOT/rel;html=path.read_text()
   self.assertEqual(validator.package_a_runtime_errors(html,path),[])
   broken=re.sub(r'<script[^>]*data-package-a-room-fit[^>]*>.*?</script>','',html,flags=re.S)
   self.assertTrue(validator.package_a_runtime_errors(broken,path))
   self.assertTrue(validator.package_a_runtime_errors(html.replace('package-a-room-fit.js','missing-fit.js'),path))
 def test_browser_fit_and_independent_gate(self):
  rules=json.loads((ROOT/'references/gate-contract.json').read_text())['rules']
  rules=[dict(r,skill='package') for r in rules if r['id']=='PACKAGE-A-ROOM-FIT-030']
  probe=render.build_probe({}, {}, rules);probe=probe[probe.index('>')+1:probe.rindex('</script>')]
  runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
  script=r'''
const fs=require('fs'),assert=require('assert/strict'),{pathToFileURL}=require('url');const c=JSON.parse(fs.readFileSync(0,'utf8'));
(async()=>{const browser=await require(c.pw).chromium.launch({headless:true,executablePath:c.chrome,args:['--allow-file-access-from-files']});try{
 const page=await browser.newPage({viewport:{width:1000,height:1000}});let checks=0;
await page.addInitScript(()=>{window.fitObservers=[];for(const key of ['MutationObserver','ResizeObserver']){const Native=window[key];window[key]=class extends Native{constructor(cb){super(cb);window.fitObservers.push(this)}}}});
 for(const file of c.assets){
  const open=async()=>{await page.goto(pathToFileURL(file).href);await page.evaluate(()=>document.fonts.ready);await page.waitForFunction(()=>!!window.PackageARoomFit);};
  const names=async text=>page.evaluate(t=>{document.querySelectorAll('.room-text').forEach(n=>n.innerHTML='<span>'+t+'</span>');window.PackageARoomFit.run()},text);
  const gate=async()=>{await page.locator('#full-poster-render-report').evaluateAll(ns=>ns.forEach(n=>n.remove()));await page.addScriptTag({content:c.probe});return await page.locator('#full-poster-render-report').evaluate(n=>JSON.parse(n.textContent).errors.filter(e=>e.rule==='PACKAGE-A-ROOM-FIT-030'));};
  await open();await names('沙海大床房');assert.equal(await page.locator('.room-text').first().evaluate(n=>getComputedStyle(n).fontSize),'28px');assert.equal((await gate()).length,0);checks++;
  await names('山'.repeat(14));let size=await page.locator('.room-text').first().evaluate(n=>parseFloat(getComputedStyle(n).fontSize));assert.ok(size<28&&size>=24);assert.equal((await gate()).length,0);checks++;
  // Content updates grow the name back without calling the runtime ourselves.
  await page.locator('.room-text').first().evaluate(n=>n.innerHTML='<span>大床房</span>');await page.waitForFunction(()=>getComputedStyle(document.querySelector('.room-text')).fontSize==='28px');checks++;
  await names('山'.repeat(40));assert.equal(await page.locator('.room-text').first().evaluate(n=>n.closest('[data-package-room-fit-state]').dataset.packageRoomFitState),'overflow');assert.ok((await gate()).length);checks++;
  await names('大床房');await page.evaluate(async()=>{window.fitObservers.forEach(o=>o.disconnect());await new Promise(requestAnimationFrame);await new Promise(requestAnimationFrame);document.querySelectorAll('.room-text').forEach(n=>n.style.setProperty('font-size','24px','important'))});assert.ok((await gate()).length);checks++;
  // ResizeObserver must respond to column changes, not just viewport events.
  await open();await names('山'.repeat(10));await page.evaluate(()=>document.querySelector('.card').style.width='540px');await page.waitForFunction(()=>parseFloat(getComputedStyle(document.querySelector('.room-text')).fontSize)<28);checks++;
  await page.evaluate(()=>document.querySelector('.card').style.width='710px');await page.waitForFunction(()=>getComputedStyle(document.querySelector('.room-text')).fontSize==='28px');checks++;
  // Two rows in one package share the longest row's fitting size.
  await open();await page.evaluate(()=>{const card=document.querySelector('.card');card.dataset.packageGroup='uniform';const row=card.querySelector('.card__row'),other=row.cloneNode(true);row.after(other);row.querySelector('.room-text').innerHTML='<span>大床房</span>';other.querySelector('.room-text').innerHTML='<span>'+('山'.repeat(14))+'</span>';window.PackageARoomFit.run()});
  const sizes=await page.locator('.card .room-text').evaluateAll(ns=>ns.map(n=>parseFloat(getComputedStyle(n).fontSize)));assert.equal(new Set(sizes).size,1);assert.ok(sizes[0]<28);checks++;
  // Separate groups must not shrink each other; names inside a group share one size.
  await open();await page.evaluate(()=>{const card=document.querySelector('.card');let root=card.closest('[data-package-group]')||card;root.dataset.packageGroup='first';const second=root.cloneNode(true);second.dataset.packageGroup='second';root.after(second);root.querySelectorAll('.room-text').forEach(n=>n.innerHTML='<span>大床房</span>');second.querySelectorAll('.room-text').forEach(n=>n.innerHTML='<span>'+('山'.repeat(14))+'</span>');window.PackageARoomFit.run()});
  assert.equal(await page.locator('[data-package-group="first"] .room-text').first().evaluate(n=>getComputedStyle(n).fontSize),'28px');assert.notEqual(await page.locator('[data-package-group="second"] .room-text').first().evaluate(n=>getComputedStyle(n).fontSize),'28px');checks++;
 }
 console.log(JSON.stringify({checks,status:'passed'}));
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
'''
  result=subprocess.run([str(runtime/'bin/node'),'-e',script],input=json.dumps({'assets':[str(ROOT/'assets/package-A-yuemushan.html'),str(ROOT/'assets/oriental/package-A-oriental.html')],'probe':probe,'pw':str(runtime/'node_modules/playwright'),'chrome':os.environ.get('CHROME_PATH','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')}),text=True,capture_output=True,timeout=90)
  self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(json.loads(result.stdout)['checks'],18)
if __name__=='__main__':unittest.main()
