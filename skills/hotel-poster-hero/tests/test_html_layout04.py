from unittest.mock import patch
import tempfile, json, subprocess, sys, unittest
from pathlib import Path
H=Path('/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-hero')
sys.path.insert(0,str(H.parent/'hotel-poster-full-poster/scripts'))
import poster_render_validator as render
import poster_asset_harness as harness
REGRESSION_CASES=['hero-layout04-reference-pass','hero-layout04-reuse-pass','hero-layout04-invalid-title-fail','hero-layout04-overflow-fail','hero-layout04-recovery-pass','hero-layout04-integration-pass']
class Hero04Tests(unittest.TestCase):
 @patch('hero_subject_review.validate_review', side_effect=lambda *args, **kwargs: [])
 def test_routes(self, _review):
  for title,valid in [('山雪畔',True),('湖山居',True),('两字',False),('四字标题',False),('山·雪畔',False)]:
   plan={'modules':[{'asset':str(H/'assets/layout-04/hero-layout-04.html')}],'preflight':{'hero_html':{'layout_id':'html-hero-04','mode':'html-photo','visible_title':title}}}
   self.assertEqual(not harness.validate_html_hero_selection(plan),valid)
 def test_browser(self):
  rules=[dict(r,skill='hero') for r in json.loads((H/'references/gate-contract.json').read_text())['rules'] if r['id']=='HERO-HTML-LAYOUT04-012']
  probe=render.build_probe({}, {}, rules);probe=probe[probe.index('>')+1:probe.rindex('</script>')]
  runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
  js=r'''const c=JSON.parse(require('fs').readFileSync(0,'utf8')),assert=require('assert/strict'),{pathToFileURL}=require('url');
(async()=>{const b=await require(c.pw).chromium.launch({headless:true,executablePath:c.chrome,args:['--allow-file-access-from-files']});const reports=[];try{const p=await b.newPage({viewport:{width:790,height:1000}});
await p.goto(pathToFileURL(c.root+'/hero-layout-04.html').href);await p.waitForFunction(()=>document.querySelector('.hero').dataset.ready==='true');
async function check(name,pass){await p.locator('#full-poster-render-report').evaluateAll(ns=>ns.forEach(n=>n.remove()));await p.addScriptTag({content:c.probe});const report=JSON.parse(await p.locator('#full-poster-render-report').textContent());const errors=report.errors.filter(e=>e.rule==='HERO-HTML-LAYOUT04-012');reports.push({name,errors});assert.equal(errors.length===0,pass,name+JSON.stringify(errors));}
await check('reference',true);
await p.evaluate(()=>{const h=document.querySelector('.hero');h.layout04.setTitle('湖山居');document.getElementById('头图-价格').querySelector('tspan').textContent='128888';h.layout04.refresh()});await check('reuse',true);
await p.evaluate(()=>document.querySelector('.hero').dataset.visibleTitle='四字标题');await check('invalid-title',false);
await p.evaluate(()=>{const h=document.querySelector('.hero');h.layout04.setTitle('湖山居');document.getElementById('text-68lg2pjz37-27').querySelector('tspan').textContent='（双人观景下午茶超长文案体验）';h.layout04.refresh()});await check('overflow',false);
await p.evaluate(()=>{document.getElementById('text-68lg2pjz37-27').querySelector('tspan').textContent='（不加价）';document.querySelector('.hero').layout04.refresh()});await check('recovery',true);
await p.setViewportSize({width:375,height:800});await p.waitForTimeout(100);assert.ok(await p.evaluate(()=>document.querySelector('.hero').getBoundingClientRect().width<=375.1));await check('narrow',true);
await p.evaluate(()=>{const frame=document.querySelector('[data-layout04-frame]');frame.removeAttribute('data-layout04-frame');frame.removeAttribute('style');const h=document.querySelector('.hero');h.style.transform='';const sibling=document.createElement('section');sibling.className='hero';sibling.id='integration-sibling';sibling.style.height='123px';frame.append(sibling);h.layout04.refresh()});await check('integration',true);assert.equal(await p.locator('#integration-sibling').evaluate(n=>getComputedStyle(n).height),'123px');assert.equal(await p.locator('#integration-sibling').evaluate(n=>getComputedStyle(n).transform),'none');
// Missing or empty optional highlights must not interrupt refresh.
for(const mode of ['definition','english','display-group','empty']){
 await p.goto(pathToFileURL(c.root+'/hero-layout-04.html').href);await p.waitForFunction(()=>document.querySelector('.hero').dataset.ready==='true');
 const result=await p.evaluate(mode=>{
  const cn=document.getElementById('text-68lg2pjz37-23'),en=document.getElementById('oriental-esthetics');
  if(mode==='definition')cn.remove();if(mode==='english')en.remove();if(mode==='display-group')en.parentElement.remove();
  if(mode==='empty'){cn.querySelector('tspan').textContent='';en.querySelector('tspan').textContent='';}
  document.querySelector('.hero').layout04.refresh();
  return ![...document.querySelectorAll('tspan')].some(n=>/NaN|Infinity/.test(n.getAttribute('x')||''));
 },mode);assert(result,mode);reports.push({name:'missing-highlight-'+mode,errors:[]});
}
require('fs').mkdirSync(require('path').dirname(c.report),{recursive:true});require('fs').writeFileSync(c.report,JSON.stringify({status:'passed',checks:reports},null,2));console.log('Layout04: '+reports.length+' browser cases passed');}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});'''
  r=subprocess.run([str(runtime/'bin/node'),'-e',js],input=json.dumps({'root':str(H/'assets/layout-04'),'probe':probe,'pw':str(runtime/'node_modules/playwright'),'chrome':'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','report':str(Path(tempfile.gettempdir())/'hotel-poster-tests'/('test_html_layout04.py.json'))}),text=True,capture_output=True,timeout=60)
  self.assertEqual(r.returncode,0,r.stderr);print(r.stdout)
if __name__=='__main__':unittest.main()
