"""Selected-asset border checks use real assets and the production probe."""
import json
import os
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_render_validator as render

PACKAGE = ROOT.parent / 'hotel-poster-package'
RULE = 'PACKAGE-ORIENTAL-STROKE-012'


class PackageStrokeTests(unittest.TestCase):
    def test_selected_asset_stroke_pass_cases(self):
        self.run_stroke_cases(failing=False)

    def test_selected_asset_stroke_fail_cases(self):
        self.run_stroke_cases(failing=True)

    def run_stroke_cases(self, failing):
        contract = json.loads((PACKAGE / 'references/gate-contract.json').read_text())
        rules = [dict(r, skill='hotel-poster-package') for r in contract['rules'] if r['id'] == RULE]
        cases = []

        def add(name, asset, layout, variant='oriental', mutate='', fails=False, modules=None):
            modules = modules if modules is not None else [{
                'id': 'package-test', 'asset': str(asset), 'package_group': 'asset-demo',
                'package_family': {'layout': layout, 'variant': variant}}]
            probe = render.build_probe({'modules': modules}, {}, rules)
            cases.append({'name': name, 'url': asset.as_uri(), 'mutate': mutate,
                          'fails': fails, 'skipped': variant == 'default',
                          'probe': probe[probe.index('>') + 1:probe.rindex('</script>')]})

        bodies = {'A': '.card__row', 'B': '.oriental-table-row--data',
                  'E': '.tier__body', 'L': '.single-price-roomlist', 'N': '.pkg-dense-body'}
        for layout, selector in bodies.items():
            asset = PACKAGE / f'assets/oriental/package-{layout}-oriental.html'
            add(layout + '-canonical', asset, layout)
            for label, declaration in [('missing-edge', 'border-left:0!important'),
                                       ('thick-edge', 'border-left-width:5px!important'),
                                       ('wrong-color', 'border-left-color:red!important')]:
                add(layout + '-' + label, asset, layout,
                    mutate=f"document.querySelector('{selector}').style.cssText += {json.dumps(declaration)}", fails=True)
            add(layout + '-benefits-extra-frame', asset, layout,
                mutate="document.querySelector('[data-package-role=benefits]').style.border='7px solid red'", fails=True)
            add(layout + '-rules-extra-shadow', asset, layout,
                mutate="document.querySelector('[data-package-role=rules]').style.boxShadow='0 0 0 2px red'", fails=True)
            add(layout + '-missing-body', asset, layout,
                mutate=f"document.querySelectorAll('{selector}').forEach(n=>n.remove())", fails=True)
            add(layout + '-missing-group', asset, layout,
                mutate="document.querySelector('[data-package-group]').remove()", fails=True)
            add(layout + '-removed-style-marker', asset, layout,
                mutate="document.querySelector('[data-package-group]').removeAttribute('data-package-style')", fails=True)
            add(layout + '-theme-color', asset, layout,
                mutate="document.querySelector('[data-package-group]').style.setProperty('--oriental-ink','#123456')")
        b = PACKAGE / 'assets/oriental/package-B-oriental.html'
        add('B-single-row', b, 'B', mutate="[...document.querySelectorAll('.oriental-table-row--data')].slice(1).forEach(n=>n.remove())")
        add('B-add-row', b, 'B', mutate="const row=document.querySelector('.oriental-table-row--data');row.parentNode.append(row.cloneNode(true))")
        e = PACKAGE / 'assets/oriental/package-E-oriental.html'
        add('E-single-tier', e, 'E', mutate="document.querySelectorAll('.tier')[1].remove()")
        add('E-add-tier', e, 'E', mutate="const tier=document.querySelector('.tier');tier.parentNode.append(tier.cloneNode(true))")
        a = PACKAGE / 'assets/oriental/package-A-oriental.html'
        add('A-missing-divider-class', a, 'A', mutate="document.querySelectorAll('.card__col').forEach(n=>n.className='')", fails=True)
        add('second-group-cannot-mask-missing-first', a, 'A', fails=True, modules=[
            {'id': 'a', 'asset': str(a), 'package_group': group,
             'package_family': {'layout': 'A', 'variant': 'oriental'}} for group in ['missing', 'asset-demo']])
        add('missing-selected-asset', a, 'A', fails=True, modules=[{
            'id': 'a', 'asset': str(a.with_name('does-not-exist.html')), 'package_group': 'asset-demo',
            'package_family': {'layout': 'A', 'variant': 'oriental'}}])
        # All existing base assets: the Oriental rule must not impose Oriental
        # border choices on any generic family, including generic H/N frames.
        for asset in sorted((PACKAGE / 'assets').glob('package-*.html')):
            add('generic-' + asset.stem, asset, asset.name.split('-')[1], variant='default')
        cases = [case for case in cases if case['fails'] == failing]
        self.assertTrue(cases)
        runtime = pathlib.Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script = r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
const {chromium}=require(cfg.playwright);
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});
 try{
  const page=await browser.newPage(), results=[];
  for(const test of cfg.cases){
   await page.goto(test.url);
   if(test.mutate) await page.evaluate(test.mutate);
   await page.addScriptTag({content:test.probe});
   const report=JSON.parse(await page.locator('#full-poster-render-report').textContent());
   results.push({name:test.name,errors:report.errors.filter(e=>e.rule===cfg.rule),
     skipped:report.checks.some(c=>c.includes(cfg.rule+' not-applicable:')),
     frames:await page.locator('iframe').count()});
  }
  console.log(JSON.stringify(results));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
'''
        payload = {'cases': cases, 'rule': RULE, 'playwright': str(runtime / 'node_modules/playwright'),
                   'chrome': os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')}
        run = subprocess.run([str(runtime / 'bin/node'), '-e', script], input=json.dumps(payload),
                             text=True, capture_output=True, timeout=120)
        self.assertEqual(run.returncode, 0, run.stderr)
        results = json.loads(run.stdout)
        self.assertEqual(len(results), len(cases))
        for case, result in zip(cases, results):
            with self.subTest(case=case['name']):
                self.assertEqual(bool(result['errors']), case['fails'], result)
                self.assertEqual(result['skipped'], case['skipped'], result)
                self.assertEqual(result['frames'], 0, result)
        print(f'Package stroke: {len(cases)} browser cases checked')


if __name__ == '__main__':
    unittest.main()
