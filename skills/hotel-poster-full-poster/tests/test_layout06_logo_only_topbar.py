"""Browser regression for the explicit Layout06 logo-only exception."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_render_validator as render


class LogoOnlyTopbarTests(unittest.TestCase):
    def test_layout06_scope_and_required_logo(self):
        contract = json.loads((ROOT / 'references/full-poster-contract.json').read_text())
        cases = []
        for layout, markup, fails in [
            ('html-hero-06', '<div class="hero__logo"></div>', False),
            ('html-hero-06', '', True),
            ('html-hero-06', '<div class="hero__logo"></div><div class="hero__addr">杭州</div>', True),
            ('html-hero-05', '<div class="hero__logo"></div>', True),
        ]:
            plan = {'modules': [{'id': 'hero-topbar'}], 'preflight': {
                'hero_html': {'layout_id': layout},
                'hero_topbar': {'mode': 'logo-only', 'address': ''},
                'hero_fade': {'state': 'disabled'},
            }}
            probe = render.build_probe(plan, contract, [])
            probe = probe[probe.index('>') + 1:probe.rindex('</script>')]
            cases.append({'probe': probe, 'markup': markup, 'fails': fails})
        script = r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try{const p=await b.newPage();for(const c of JSON.parse(require('fs').readFileSync(0,'utf8'))){
await p.setContent('<main class="poster"><div class="hero"><div class="hero__top">'+c.markup+'</div></div></main>');
await p.addScriptTag({content:c.probe});await p.waitForSelector('#full-poster-render-report',{state:'attached'});
const report=await p.locator('#full-poster-render-report').textContent();
const failed=JSON.stringify(JSON.parse(report).errors||[]).includes('FP-HERO-TOPBAR-008');
if(failed!==c.fails)throw Error('Unexpected topbar result: '+report);
}}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});
"""
        result = subprocess.run(['node', '-e', script], input=json.dumps(cases), text=True,
                                capture_output=True, timeout=60, env=os.environ.copy())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
