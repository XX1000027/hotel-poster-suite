"""Run the existing final style probe on real assets; isolate icon assertions.

Other style errors (including the separately tracked N header issue) are not
treated as icon failures, nor does this test certify the full asset render.
"""
import json
import os
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PACKAGE = ROOT.parent / 'hotel-poster-package'
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_render_validator as render


class OrientalIconTests(unittest.TestCase):
    def test_selected_asset_icon_browser_cases(self):
        contract = json.loads((PACKAGE / 'references/gate-contract.json').read_text())
        rule = next(dict(r, skill='hotel-poster-package') for r in contract['rules']
                    if r['id'] == 'PACKAGE-ORIENTAL-STYLE-011')
        cases = []

        def add(layout, mutation='', fails=False, selected=None, variant='oriental'):
            asset = PACKAGE / f'assets/oriental/package-{layout}-oriental.html'
            selected_asset = PACKAGE / f'assets/oriental/package-{selected or layout}-oriental.html'
            plan = {'modules': [{'id': 'package-demo', 'package_group': 'asset-demo',
                     'asset': str(selected_asset),
                     'package_family': {'layout': selected or layout, 'variant': variant}}],
                    'preflight': {'package_style': {'id': variant, 'minimum_role_counts':
                        {r: 0 for r in ['header', 'price-room-copy', 'benefit-tag', 'benefit-body', 'rule-key', 'rule-body']}}}}
            probe = render.build_probe(plan, {}, [rule])
            cases.append({'name': f'{layout}-{mutation}-{selected}-{variant}',
                          'html': asset.read_text(), 'mutation': mutation, 'fails': fails,
                          'probe': probe[probe.index('>')+1:probe.rindex('</script>')]})

        for layout in 'ABELN':
            add(layout)
            if layout != 'N':
                add(layout, 'remove', True)
                add(layout, 'before', True)
        add('N', 'extra', True)
        add('E', 'pretend-N', True)  # HTML alone cannot grant N's exception.
        add('N', selected='E', fails=True)
        for layout in 'AB':
            add(layout, 'remove', variant='default')  # Generic style not subject to this rule.
        runtime = pathlib.Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script = r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
const {chromium}=require(cfg.playwright);
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});
 try{
  const page=await browser.newPage(), results=[];
  for(const test of cfg.cases){
   await page.setContent(test.html);
   await page.evaluate(m=>{
    const tag=document.querySelector('[data-oriental-role="benefit-tag"]');
    const icon=tag.querySelector('img,svg');
    if(m==='remove'||m==='pretend-N') icon.remove();
    if(m==='before') tag.prepend(icon);
    if(m==='extra') tag.append(document.createElement('img'));
    if(m==='pretend-N') tag.closest('[data-package-group]').setAttribute('data-layout','N');
   },test.mutation);
   await page.addScriptTag({content:test.probe});
   const report=JSON.parse(await page.locator('#full-poster-render-report').textContent());
   const errors=report.errors.filter(e=>e.rule==='PACKAGE-ORIENTAL-STYLE-011' &&
    (e.message.includes('category must be followed')||e.message.includes('categories must remain text-only')));
   results.push({name:test.name,failed:errors.length>0,errors});
  }
  console.log(JSON.stringify(results));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
'''
        payload = {'cases': cases, 'playwright': str(runtime / 'node_modules/playwright'),
                   'chrome': os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')}
        run = subprocess.run([str(runtime / 'bin/node'), '-e', script], input=json.dumps(payload),
                             text=True, capture_output=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        results = json.loads(run.stdout)
        self.assertEqual(len(results), len(cases))
        for case, result in zip(cases, results):
            with self.subTest(case=case['name']):
                self.assertEqual(result['failed'], case['fails'], result)


if __name__ == '__main__':
    unittest.main()
