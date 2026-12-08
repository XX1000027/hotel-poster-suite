"""Multiple planned groups through the harness and real final browser probe."""
import copy
import json
import os
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_asset_harness as harness
import poster_render_validator as render


def fixture():
    plan = {'modules': [{'id': 'package-' + g, 'package_group': g,
             'package_family': {'layout': 'L', 'variant': 'oriental'}} for g in ('one', 'two')],
            'preflight': {'package_style': {'id': 'oriental', 'minimum_role_counts': {
                'header': 0, 'price-room-copy': 2, 'benefit-tag': 2,
                'benefit-body': 2, 'rule-key': 2, 'rule-body': 2}}}}
    def group(g):
        return f'''<section data-package-group="{g}" data-layout="L" data-package-family="L-oriental" data-package-style="oriental" data-benefits-state="present" data-rules-state="present">
        <div data-package-role="price-room"><p data-oriental-role="price-room-copy">房型</p></div>
        <div data-package-role="benefits"><div data-oriental-role="benefit-tag">享<svg width="20" height="20"></svg></div><p data-oriental-role="benefit-body">权益</p></div>
        <div data-package-role="rules"><span data-oriental-role="rule-key">规则</span><span data-oriental-role="rule-body">日期</span></div></section>'''
    css = '''<style>[data-oriental-role]{font-family:"Sky Heart Clear Serif SC"}
    [data-oriental-role="benefit-body"],[data-oriental-role="rule-body"]{font-family:"PingFang SC"}</style>'''
    return plan, css, group


def cases():
    plan, css, group = fixture()
    result = [('two-pass', plan, css + group('one') + group('two'), False)]
    single = copy.deepcopy(plan); single['modules'].pop()
    single['preflight']['package_style']['minimum_role_counts'] = {
        k: v // 2 for k, v in plan['preflight']['package_style']['minimum_role_counts'].items()}
    result.append(('single-pass', single, css + group('one'), False))
    for name, html in [('missing', group('one')), ('duplicate', group('one') + group('one') + group('two')),
                       ('extra', group('one') + group('two') + group('three')),
                       ('nested', group('one').replace('</section>', group('two') + '</section>')),
                       ('lost-style', group('one') + group('two').replace('data-package-style="oriental"', '')),
                       ('missing-count', group('one') + group('two').replace('data-oriental-role="rule-body"', ''))]:
        result.append((name, plan, css + html, True))
    generic = copy.deepcopy(plan); generic['preflight']['package_style']['id'] = 'default'
    result.append(('generic-unaffected', generic, css, False))
    return result


class OrientalGroupTests(unittest.TestCase):
    def test_harness_group_cases(self):
        for name, plan, html, fails in cases():
            with self.subTest(case=name):
                self.assertEqual(bool(harness.validate_oriental_package_groups(plan, html)), fails)
                if not fails and name != 'generic-unaffected':
                    self.assertEqual(harness.validate_package_family_output(plan, html, None), [])

    def test_oriental_group_browser_cases(self):
        contract = json.loads((ROOT.parent / 'hotel-poster-package/references/gate-contract.json').read_text())
        rule = next(dict(r, skill='hotel-poster-package') for r in contract['rules'] if r['id'] == 'PACKAGE-ORIENTAL-STYLE-011')
        tests = []
        browser_cases = cases()
        plan, css, group = fixture()
        browser_cases.append(('second-group-wrong-font', plan, css + group('one') +
            group('two').replace('data-oriental-role="benefit-body"',
                'data-oriental-role="benefit-body" style="font-family:serif"'), True))
        for name, plan, html, fails in browser_cases:
            probe = render.build_probe(plan, {}, [rule])
            tests.append(dict(name=name, html=html, fails=fails, probe=probe[probe.index('>')+1:probe.rindex('</script>')]))
        runtime = pathlib.Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script = r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
const {chromium}=require(cfg.playwright);
(async()=>{const browser=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});
try{const page=await browser.newPage(),results=[];
for(const t of cfg.tests){await page.setContent(t.html);await page.addScriptTag({content:t.probe});
const report=JSON.parse(await page.locator('#full-poster-render-report').textContent());
results.push({name:t.name,errors:report.errors.filter(e=>e.rule==='PACKAGE-ORIENTAL-STYLE-011')});}
console.log(JSON.stringify(results));}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
'''
        run = subprocess.run([str(runtime/'bin/node'), '-e', script], input=json.dumps(dict(tests=tests,
            playwright=str(runtime/'node_modules/playwright'), chrome=os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'))),
            text=True, capture_output=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        results = json.loads(run.stdout)
        self.assertEqual(len(results), len(tests))
        for test, result in zip(tests, results):
            with self.subTest(case=test['name']):
                self.assertEqual(bool(result['errors']), test['fails'], result)


if __name__ == '__main__':
    unittest.main()
