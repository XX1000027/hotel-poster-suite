import importlib.util,json,subprocess,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class BottomPaddingTests(unittest.TestCase):
 def test_browser_cascade(self):
  sys.path.insert(0,str(ROOT.parent/'hotel-poster-full-poster/scripts'))
  import poster_render_validator as render
  rules=[dict(r,skill='package') for r in json.loads((ROOT/'references/gate-contract.json').read_text())['rules'] if r['id']=='PACKAGE-L-BREATHING-005']
  probe=render.build_probe({}, {}, rules);probe=probe[probe.index('>')+1:probe.rindex('</script>')]
  script=r"""
const fs=require('fs'),assert=require('assert/strict'),{pathToFileURL}=require('url'),c=JSON.parse(fs.readFileSync(0,'utf8'));
(async()=>{const b=await require(c.pw).chromium.launch({headless:true,executablePath:c.chrome});try{const page=await b.newPage();let checks=0;
for(const file of c.assets){for(const css of ['', '.combined-block{padding-bottom:0}', '.combined-block{padding:32px 40px 0}', 'body .combined-block{padding-bottom:0!important}', '.combined-block{padding-bottom:34px}']){
await page.goto(pathToFileURL(file).href);if(css)await page.addStyleTag({content:css});await page.addScriptTag({content:c.probe});const errors=await page.locator('#full-poster-render-report').evaluate(n=>JSON.parse(n.textContent).errors.filter(e=>e.rule==='PACKAGE-L-BREATHING-005'));assert.equal(errors.length>0,css.includes(':0')||css.includes('40px 0'),file+css);checks++;
}}console.log(JSON.stringify({status:'passed',checks}));}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});
"""
  runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
  result=subprocess.run([str(runtime/'bin/node'),'-e',script],input=json.dumps({'assets':[str(ROOT/'assets/package-L-p10-single-price-roomlist.html'),str(ROOT/'assets/oriental/package-L-oriental.html')],'probe':probe,'pw':str(runtime/'node_modules/playwright'),'chrome':'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}),text=True,capture_output=True,timeout=90)
  self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(json.loads(result.stdout)['checks'],10)
if __name__=='__main__':unittest.main()
