"""Regression for approved module copy and legacy padding shorthand."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_render_validator as render
from test_legacy_check_delegation import LegacyDelegationTests, sample


class FinalGateFixTests(unittest.TestCase):
    def test_padding_shorthand_both_themes(self):
        runner = LegacyDelegationTests()
        for theme in ('default', 'oriental'):
            html = sample(theme).replace('<!-- VALIDATOR-OPTOUT: canonical-structure | reason: isolated migration fixture -->', '')
            html = html.replace('.package-section{padding-top:100px}', '.package-section{padding:100px 40px 0}')
            good = runner.run_old(html)
            self.assertNotIn('hero→pkg 100 间距未验证', good.stdout)
            bad = runner.run_old(html.replace('padding:100px 40px 0', 'padding:90px 40px 0'))
            self.assertIn('hero→pkg 100 间距未验证', bad.stdout)

    def test_browser_approved_copy_is_module_scoped(self):
        cases = []
        for theme in ('default', 'oriental'):
            plan = {'preflight': {'poster_style': {'id': theme}},
                    '_content_contract': {'store': {'address': '原PDF地址'}},
                    'integrity_contract': {'module_copy_contract': {
                        'hero': {'source_literals': ['(云南·香格里拉)']},
                        'package': {'source_literals': ['套餐内容']}}}}
            probe = render.build_probe(plan, {}, [])
            probe = probe[probe.index('>')+1:probe.rindex('</script>')]
            for owner, text, passed in [('hero', '(云南·香格里拉)', True),
                                        ('hero', '(云南·丽江)', False),
                                        ('package', '(云南·香格里拉)', False),
                                        ('hero', '原PDF地址', False)]:
                cases.append({'probe': probe, 'html': '<main class="poster"><section data-copy-module="'+owner+'">'+text+'</section></main>', 'passed': passed})
        runtime = Path('/__HOTEL_POSTER_SUITE__/home/.cache/codex-runtimes/codex-primary-runtime/dependencies/node')
        script = """
const c=JSON.parse(require('fs').readFileSync(0,'utf8'));
(async()=>{const b=await require(c.playwright).chromium.launch({headless:true,executablePath:c.chrome});
try{const p=await b.newPage(),out=[];for(const t of c.cases){await p.setContent(t.html);await p.addScriptTag({content:t.probe});const r=JSON.parse(await p.locator('#full-poster-render-report').textContent());out.push(r.errors.filter(e=>e.rule==='FP-CONTENT-PROVENANCE-016'));}console.log(JSON.stringify(out));}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1)});
"""
        result = subprocess.run([str(runtime/'bin/node'), '-e', script], input=json.dumps({
            'cases': cases, 'playwright': str(runtime/'node_modules/playwright'),
            'chrome': os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')}),
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        for case, errors in zip(cases, json.loads(result.stdout)):
            self.assertEqual(not errors, case['passed'], errors)


if __name__ == '__main__':
    unittest.main()
