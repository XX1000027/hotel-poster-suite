"""Focused browser and report-consumer tests, not a visual golden poster."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_render_validator as render
import poster_asset_harness as harness

RUNTIME = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
RULE = 'FP-ORIENTAL-MODULE-COVERAGE-026'


def plan(*names, theme='oriental'):
    return {'modules': [{'id': name + '-main'} for name in names],
            'preflight': {'poster_style': {'id': theme}}}


class OrientalCoverageScopeTests(unittest.TestCase):
    def test_report_scope_uses_plan_not_five_mandatory_modules(self):
        selected = plan('package', 'zone1', 'rooms', 'notice')
        coverage = {name: {'passed': 1, 'total': 1} for name in ('package', 'zone1', 'rooms', 'notice')}
        coverage['zone2'] = {'passed': 0, 'total': 0, 'status': 'not-applicable'}
        self.assertEqual(harness.oriental_coverage_errors(selected, coverage), [])
        selected['modules'].append({'id': 'zone2-main'})
        self.assertTrue(harness.oriental_coverage_errors(selected, coverage))
        del coverage['zone2']
        self.assertTrue(harness.oriental_coverage_errors(selected, coverage))
        coverage['zone2'] = {'passed': 1, 'total': 2}
        self.assertTrue(harness.oriental_coverage_errors(selected, coverage))
        coverage['zone2'] = {'passed': 2, 'total': 2}
        self.assertEqual(harness.oriental_coverage_errors(selected, coverage), [])

    def test_copy_manifest_and_module_ids_define_scope_not_title_state(self):
        selected = plan('package')
        selected['preflight']['module_titles'] = {'zone2': 'none', 'package': 'none'}
        selected['integrity_contract'] = {'module_copy_contract': {'zone2': {}}}
        self.assertEqual(render.expected_oriental_modules(selected), ['package', 'zone2'])

    def test_unplanned_rendered_bad_style_is_not_ignored(self):
        self.assertTrue(harness.oriental_coverage_errors(plan(), {'zone2': {'passed': 0, 'total': 1}}))

    def test_browser_optional_missing_and_default_cases(self):
        package = '''<section class="package-section"><div class="oriental-package" data-package-group="test">
          <div data-oriental-role="price-room-copy"></div><div data-oriental-role="benefit-body"></div>
          <div data-oriental-role="rule-body"></div></div></section>'''
        zone2 = '''<div class="zone2"><div data-zone2-item-id="z2-1" data-zone2-body-required="true">
          <div class="zone2-copy" style="font:24px/1.6 'Sky Heart';color:#5d453e;width:540px">测试正文</div></div></div>'''
        cases = [
            ('oriental-no-zone2-pass', plan('package'), package, True),
            ('oriental-planned-zone2-missing-fail', plan('package', 'zone2'), package, False),
            ('oriental-zone2-pass', plan('package', 'zone2'), package + zone2, True),
            ('oriental-zone2-wrong-style-fail', plan('package', 'zone2'), package + zone2.replace('24px/1.6', '20px/1.6'), False),
            ('oriental-package-missing-fail', plan('package'), '', False),
            ('oriental-without-package-still-checks-zone2-fail', plan('zone2'), zone2.replace('24px/1.6', '20px/1.6'), False),
            ('default-no-zone2-pass', plan('package', theme='default'), package, True),
            ('default-does-not-run-oriental-gate', plan('package', 'zone2', theme='default'), package + zone2.replace('24px/1.6', '20px/1.6'), True),
        ]
        payload_cases = []
        for name, selected, body, passing in cases:
            probe = render.build_probe(selected, {}, [])
            payload_cases.append({'id': name, 'pass': passing, 'plan': selected,
                'html': '<main class="poster" data-style-variant="oriental">' + body + '</main>',
                'probe': probe[probe.index('>') + 1:probe.rindex('</script>')]})
        script = r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
const {chromium}=require(cfg.playwright);
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});
 try {
  const page=await browser.newPage(), results=[];
  for(const test of cfg.cases){
   await page.setContent(test.html);
   await page.addScriptTag({content:test.probe});
   const report=JSON.parse(await page.locator('#full-poster-render-report').textContent());
   results.push({id:test.id,coverage:report.oriental_coverage,errors:report.errors.filter(e=>e.rule===cfg.rule)});
  }
  console.log(JSON.stringify(results));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
'''
        payload = {'cases': payload_cases, 'rule': RULE,
            'playwright': str(RUNTIME / 'node_modules/playwright'),
            'chrome': os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')}
        run = subprocess.run([str(RUNTIME / 'bin/node'), '-e', script], input=json.dumps(payload),
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, f'Browser/probe failed, not a rule result: {run.stderr}')
        results = json.loads(run.stdout)
        self.assertEqual(len(results), len(cases))
        for result, (_, selected, _, passing) in zip(results, cases):
            with self.subTest(case=result['id']):
                self.assertEqual(not result['errors'], passing, result)
                if selected['preflight']['poster_style']['id'] == 'default':
                    self.assertEqual(result['coverage'], {})
                else:
                    self.assertEqual(not harness.oriental_coverage_errors(selected, result['coverage']), passing, result)
        self.assertEqual(results[0]['coverage']['zone2']['status'], 'not-applicable')


if __name__ == '__main__':
    unittest.main()
