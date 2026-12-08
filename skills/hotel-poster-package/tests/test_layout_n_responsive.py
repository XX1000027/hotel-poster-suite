"""N responsiveness: real asset geometry and the existing overflow gate."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
RULE = 'PACKAGE-RENDER-OVERFLOW-014'


class LayoutNResponsiveTests(unittest.TestCase):
    def test_responsive_geometry_and_overflow_gate(self):
        sys.path.insert(0, str(ROOT.parent / 'hotel-poster-full-poster/scripts'))
        spec = importlib.util.spec_from_file_location('n_render', ROOT.parent / 'hotel-poster-full-poster/scripts/poster_render_validator.py')
        render = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(render)
        gates = json.loads((ROOT / 'references/gate-contract.json').read_text())
        rules = [dict(r, skill='hotel-poster-package') for r in gates['rules'] if r['id'] == RULE]
        probe = render.build_probe({'modules': []}, {}, rules)
        runtime = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script = r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
const {chromium}=require(cfg.playwright);
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});
 try {
  const page=await browser.newPage(), results=[];
  const cases=[790,640,480,375,320].map(width=>({width,name:`oriental-${width}`}));
  cases.push({width:1000,embedded:440,name:'embedded-440'},
    {width:375,long:true,name:'long-copy'},
    {width:375,broken:true,name:'old-fixed-width'},
    {width:790,generic:true,name:'generic-standard'});
  for(const test of cases){
   await page.setViewportSize({width:test.width,height:900});
   await page.goto(test.generic?cfg.generic:cfg.oriental);
   await page.evaluate(()=>document.fonts.ready);
   await page.evaluate(t=>{
    document.querySelector('.pkg-dense-section').setAttribute('data-package-group','asset-demo');
    if(t.embedded)document.querySelector('.poster').style.width=t.embedded+'px';
    if(t.long){
     document.querySelectorAll('.pkg-dense-store-name').forEach(n=>n.textContent='示例古城庭院景观度假酒店门店');
     document.querySelectorAll('.pkg-dense-entry').forEach(n=>n.textContent='庭院景观家庭亲子大床房(含双人早餐)');
     document.querySelectorAll('.pkg-dense-benefit__items>div').forEach(n=>n.textContent='每次入住享双人早餐及一份欢迎水果，具体使用时间以门店说明为准');
    }
    if(t.broken){
     document.querySelector('.pkg-dense-card').style.width='730px';
     document.querySelectorAll('.pkg-dense-head,.pkg-dense-body').forEach(n=>n.style.gridTemplateColumns='370px 360px');
    }
   },test);
   const geometry=await page.evaluate(()=>{
    const rect=s=>document.querySelector(s).getBoundingClientRect().toJSON();
    return {card:rect('.pkg-dense-card'),head:rect('.pkg-dense-head'),left:rect('.pkg-dense-left'),right:rect('.pkg-dense-right'),
     section:rect('.pkg-dense-section'),headColumns:getComputedStyle(document.querySelector('.pkg-dense-head')).gridTemplateColumns.split(' ').map(parseFloat),
     priceFont:parseFloat(getComputedStyle(document.querySelector('.pkg-dense-price-text')).fontSize),
     pageOverflow:document.documentElement.scrollWidth>innerWidth+1};
   });
   if(cfg.screenshotDir && ['oriental-790','oriental-375'].includes(test.name))
    await page.screenshot({path:cfg.screenshotDir+'/'+test.name+'.png',fullPage:true});
   await page.addScriptTag({content:cfg.probe});
   const report=JSON.parse(await page.locator('#full-poster-render-report').textContent());
   results.push({test,geometry,errors:report.errors.filter(e=>e.rule===cfg.rule)});
  }
  console.log(JSON.stringify(results));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
'''
        cfg = dict(playwright=str(runtime / 'node_modules/playwright'),
                   chrome=os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
                   oriental=(ROOT / 'assets/oriental/package-N-oriental.html').as_uri(),
                   generic=(ROOT / 'assets/package-N-dense-exchange-split.html').as_uri(),
                   probe=probe[probe.index('>') + 1:probe.rindex('</script>')], rule=RULE,
                   screenshotDir=os.environ.get('N_RESPONSIVE_SCREENSHOTS'))
        run = subprocess.run([str(runtime / 'bin/node'), '-e', script], input=json.dumps(cfg),
                             text=True, capture_output=True, timeout=120)
        self.assertEqual(run.returncode, 0, run.stderr)
        results = json.loads(run.stdout)
        self.assertEqual(len(results), 9)
        for result in results:
            case, g = result['test'], result['geometry']
            with self.subTest(case=case['name']):
                if case.get('broken'):
                    self.assertTrue(result['errors'], result)
                    continue
                self.assertFalse(result['errors'], result)
                self.assertFalse(g['pageOverflow'], result)
                self.assertLessEqual(g['card']['right'], g['section']['right'] + 1)
                self.assertAlmostEqual(g['left']['y'], g['right']['y'], delta=1)
                self.assertAlmostEqual(g['left']['right'], g['right']['x'], delta=1)
                self.assertAlmostEqual(g['headColumns'][0] / g['headColumns'][1], 370 / 360, delta=.001)
                self.assertAlmostEqual(g['head']['x'] + g['headColumns'][0], g['right']['x'], delta=1)
                if case['width'] == 790:
                    self.assertAlmostEqual(g['card']['width'], 730, delta=.1)
                    self.assertAlmostEqual(g['priceFont'], 36, delta=.1)
        print('Layout N: 9 browser cases checked (8 pass, 1 old-width rejection)')


if __name__ == '__main__':
    unittest.main()
