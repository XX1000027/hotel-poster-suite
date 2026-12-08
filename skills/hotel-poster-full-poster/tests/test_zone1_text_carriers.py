import copy
import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_asset_harness as harness
import poster_render_validator as render

ZONE = ROOT.parent / 'hotel-poster-zone1-narrative'
CONTRACT = json.loads((ROOT / 'references/full-poster-contract.json').read_text())
RULE = next(r for r in json.loads((ZONE / 'references/gate-contract.json').read_text())['rules'] if r['id'] == 'ZONE1-STRUCTURE-CLOSED-006')


class TextCarrierTests(unittest.TestCase):
    def test_selected_asset_carriers_pass_and_fail_in_both_styles(self):
        cases = []
        layouts = [
            ('zone1-double-landscape-stack.html', '<div class="sec-center"><div class="body">原文</div></div>'),
            ('zone1-style5-embedded-copy.html', '<div class="grp"><div class="right"><div class="body">原文</div></div></div>'),
            ('zone1-5mosaic-mixed-orientation.html', '<div class="sec-center"><div class="body">原文</div></div>'),
            ('zone1-oriental-s1-double-landscape.html', '<div class="section-copy"><p class="section-copy__body">原文</p></div>'),
        ]
        for theme in ('default', 'oriental'):
            for filename, body in layouts:
                plan = {'modules': [{'id':'zone1-s1', 'section_id':'s1', 'asset':str(ZONE/'assets'/filename)}],
                        'preflight': {'poster_style': {'id':theme}, 'zone1':{}}}
                carriers, errors = harness.zone1_text_carriers(plan, CONTRACT)
                self.assertEqual(errors, [])
                self.assertTrue(any(s.startswith('[data-zone1-section-id="s1"] > ') for s in carriers))
                plan['preflight']['zone1']['text_carrier_selectors'] = carriers
                for name, content, sid, passing in (
                    ('asset-position-pass', body, 's1', True),
                    ('optional-copy-absent-pass', '', 's1', True),
                    ('script-not-copy-pass', body+'<script>void 0;</script>', 's1', True),
                    ('invented-heading-fail', body+'<h3>额外标题</h3>', 's1', False),
                    ('wrong-position-fail', '<div class="body">原文</div>', 's1', False),
                    ('wrong-section-fail', body, 's2', False),
                    ('hidden-copy-fail', body.replace('>原文<',' style="display:none">原文<'), 's1', False),
                    ('manual-broad-allowlist-fail', body, 's1', False),
                    ('changed-asset-fail', body, 's1', False),
                ):
                    variant = copy.deepcopy(plan)
                    if name == 'manual-broad-allowlist-fail':
                        variant['preflight']['zone1']['text_carrier_selectors'] = ['.gongqu']
                    if name == 'changed-asset-fail':
                        variant['modules'][0]['asset_sha256'] = 'stale'
                    probe = render.build_probe(variant, CONTRACT, [RULE])
                    probe = probe[probe.index('>')+1:probe.rindex('</script>')]
                    html = '<main class="poster"><section class="public-section"><div class="gongqu"><article data-zone1-section-id="'+sid+'">'+content+'</article></div></section></main>'
                    cases.append({'id':theme+':'+filename+':'+name,'html':html,'probe':probe,'passing':passing})
        runtime = pathlib.Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        js = r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
(async()=>{const b=await require(cfg.pw).chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--no-sandbox']});try{const p=await b.newPage(),out=[];for(const c of cfg.cases){await p.setContent(c.html);await p.addScriptTag({content:c.probe});const r=JSON.parse(await p.locator('#full-poster-render-report').textContent());out.push({id:c.id,errors:r.errors.filter(e=>e.rule==='ZONE1-STRUCTURE-CLOSED-006')});}console.log(JSON.stringify(out));}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});
'''
        run = subprocess.run([str(runtime/'bin/node'),'-e',js], input=json.dumps({'cases':cases,'pw':str(runtime/'node_modules/playwright')}),capture_output=True,text=True,timeout=60)
        self.assertEqual(run.returncode,0,run.stderr)
        results=json.loads(run.stdout)
        self.assertEqual(len(results),len(cases))
        for case,result in zip(cases,results):
            with self.subTest(case=case['id']):
                self.assertEqual(not result['errors'],case['passing'],result)

    def test_all_registered_assets_and_opener_ownership(self):
        routes=json.loads((ZONE/'references/canonical-asset-routing.json').read_text())['routes']
        for route in routes:
            with self.subTest(asset=route['asset']):
                selectors,errors=harness.zone1_text_carriers({'modules':[{'id':'zone1-test','section_id':'test','asset':str(ZONE/route['asset'])}]},CONTRACT)
                self.assertEqual(errors,[])
                self.assertIn(CONTRACT['zone1_opener']['selector'],selectors)
                self.assertIn(CONTRACT['zone1_opener']['address_selector'],selectors)
                self.assertTrue(any(s.startswith('[data-zone1-section-id="test"] > ') for s in selectors))
                self.assertNotIn('.gongqu',selectors)


if __name__=='__main__':
    unittest.main()
