"""Browser regression for title-shape recognition, not full-poster approval."""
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


class OrientalHeaderTests(unittest.TestCase):
    def test_selected_asset_header_browser_cases(self):
        contract = json.loads((PACKAGE / 'references/gate-contract.json').read_text())
        rule = next(dict(r, skill='hotel-poster-package') for r in contract['rules']
                    if r['id'] == 'PACKAGE-ORIENTAL-STYLE-011')
        cases = []

        def add(layout, mutation='', fails=False, selected=None, variant='oriental'):
            asset = PACKAGE / f'assets/oriental/package-{layout}-oriental.html'
            plan = {'modules': [{'id': 'package-demo', 'package_group': 'asset-demo',
                     'asset': str(PACKAGE / f'assets/oriental/package-{selected or layout}-oriental.html'),
                     'package_family': {'layout': selected or layout, 'variant': variant}}],
                    'preflight': {'package_style': {'id': variant, 'minimum_role_counts':
                        {r: 0 for r in ['header', 'price-room-copy', 'benefit-tag', 'benefit-body', 'rule-key', 'rule-body']}}}}
            probe = render.build_probe(plan, {}, [rule])
            cases.append({'name': f'{layout}-{mutation}-{selected}-{variant}',
                          'url': asset.as_uri(), 'mutation': mutation, 'fails': fails,
                          'probe': probe[probe.index('>')+1:probe.rindex('</script>')]})

        for layout in 'ABEN':
            add(layout)
            for mutation in ('remove', 'mask', 'width', 'hidden', 'clip'):
                add(layout, mutation, True)
        add('L')  # Headerless L must not acquire a header requirement.
        add('N', 'marker', True)
        add('N', selected='B', fails=True)
        add('N', 'remove', variant='default')  # No Oriental gate in generic mode.
        runtime = pathlib.Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script = r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
const {chromium}=require(cfg.playwright);
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});
 try{
  const page=await browser.newPage(),results=[];
  for(const test of cfg.cases){
   await page.goto(test.url);
   await page.evaluate(()=>document.fonts.ready);
   await page.evaluate(m=>{
    const header=document.querySelector('[data-oriental-role="header"]');
    if(!header)return;
    const shape=header.querySelector('[data-oriental-header-component="canonical-mask-v1"]')||header.querySelector('.oriental-header-shape');
    if(m==='remove')shape.remove();
    if(m==='mask')shape.style.setProperty('mask-image','none','important');
    if(m==='width')shape.style.setProperty('width','40px','important');
    if(m==='hidden')shape.style.setProperty('visibility','hidden','important');
    if(m==='clip')shape.style.setProperty('clip-path','inset(10px)','important');
    if(m==='marker')header.removeAttribute('data-oriental-header-component');
   },test.mutation);
   await page.addScriptTag({content:test.probe});
   const report=JSON.parse(await page.locator('#full-poster-render-report').textContent());
   const errors=report.errors.filter(e=>e.rule==='PACKAGE-ORIENTAL-STYLE-011' &&
    (e.message.includes('every oriental header')||e.message.includes('canonical oriental header component')));
   results.push({name:test.name,failed:errors.length>0,errors});
  }
  console.log(JSON.stringify(results));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
'''
        run = subprocess.run([str(runtime / 'bin/node'), '-e', script], input=json.dumps({
            'cases': cases, 'playwright': str(runtime / 'node_modules/playwright'),
            'chrome': os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')}),
            text=True, capture_output=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        results = json.loads(run.stdout)
        self.assertEqual(len(results), len(cases))
        for case, result in zip(cases, results):
            with self.subTest(case=case['name']):
                self.assertEqual(result['failed'], case['fails'], result)


if __name__ == '__main__':
    unittest.main()
