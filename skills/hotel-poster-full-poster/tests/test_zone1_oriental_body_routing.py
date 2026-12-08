"""Exercise selected-asset body discovery and the production browser checks."""
import json
import os
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
ZONE1 = ROOT.parent / 'hotel-poster-zone1-narrative'
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_render_validator as render


class Zone1BodyRoutingTests(unittest.TestCase):
    def test_selected_body_browser_cases(self):
        contract = json.loads((ZONE1 / 'references/gate-contract.json').read_text())
        rule = next(dict(r, skill='hotel-poster-zone1-narrative') for r in contract['rules'] if r['id'] == 'ZONE1-ORIENTAL-BODY-TYPOGRAPHY-018')
        cases = []
        assets = [('zone1-oriental-s1-double-landscape.html', 'oriental-s1'),
                  ('zone1-landscape-plus-style5-v2.html', 'zone1-l-plus-s5'),
                  ('zone1-style5-embedded-copy.html', 'z1-sec')]
        for filename, root_class in assets:
            asset = ZONE1 / 'assets' / filename
            for mode in ('good', 'wrong-font', 'wrong-size', 'wrong-color', 'missing', 'empty-approved', 'empty-unknown', 'invented', 'default'):
                body = None if mode in ('empty-approved', 'invented') else '来源正文'
                sections = [] if mode == 'empty-unknown' else [{'id': 's1', 'body': body}]
                plan = {'modules': [{'id': 'zone1-main', 'section_id': 's1', 'asset': str(asset), 'reused_classes': [root_class]}],
                        'preflight': {'poster_style': {'id': 'default' if mode == 'default' else 'oriental'}},
                        '_content_contract': {'zone1': {'sections': sections}}}
                probe = render.build_probe(plan, {}, [rule])
                cases.append(dict(name=filename+'-'+mode, html=asset.read_text(), root=root_class, mode=mode,
                    passed=mode in ('good', 'empty-approved', 'default'), probe=probe[probe.index('>')+1:probe.rindex('</script>')]))
        runtime = pathlib.Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script = r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
const {chromium}=require(cfg.playwright);
(async()=>{const browser=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});
try{const page=await browser.newPage(),results=[];
for(const t of cfg.cases){await page.setContent(t.html);await page.evaluate(t=>{
const root=document.querySelector('.'+t.root);root.dataset.zone1SectionId='s1';
const poster=document.createElement('main');poster.className='poster';poster.dataset.styleVariant='oriental';
root.parentElement.insertBefore(poster,root);poster.append(root);
// Ensure this wrapper is the first Oriental poster used by the probe.
for(const other of document.querySelectorAll('.poster'))if(other!==poster)other.removeAttribute('data-style-variant');
const bodies=root.querySelectorAll('[data-copy-slot="body"],[data-zone1-body],.section-copy__body,.body-center-540');
for(const body of bodies){body.textContent='来源正文';body.setAttribute('style',"font:24px/1.6 'Sky Heart Clear Serif SC';color:#5d453e");
if(t.mode==='wrong-font'||t.mode==='default')body.style.fontFamily='Arial';
if(t.mode==='wrong-size')body.style.fontSize='20px';
if(t.mode==='wrong-color')body.style.color='red';
if(['missing','empty-approved','empty-unknown'].includes(t.mode))body.remove();}
},t);await page.addScriptTag({content:t.probe});
const report=JSON.parse(await page.locator('#full-poster-render-report').textContent());
results.push({name:t.name,errors:report.errors.filter(e=>e.rule==='FP-ORIENTAL-MODULE-COVERAGE-026'||e.rule==='ZONE1-ORIENTAL-BODY-TYPOGRAPHY-018')});}
console.log(JSON.stringify(results));}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
'''
        run = subprocess.run([str(runtime/'bin/node'), '-e', script], input=json.dumps(dict(cases=cases,
            playwright=str(runtime/'node_modules/playwright'), chrome=os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'))),
            text=True, capture_output=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        results = json.loads(run.stdout)
        self.assertEqual(len(results), len(cases))
        for case, result in zip(cases, results):
            with self.subTest(case=case['name']):
                self.assertEqual(not result['errors'], case['passed'], result)


if __name__ == '__main__':
    unittest.main()
