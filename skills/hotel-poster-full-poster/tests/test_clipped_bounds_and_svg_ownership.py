"""Keep cropped-Hero and SVG fixes narrow: real spacing/ownership errors fail."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_render_validator as render


class ExistingFixRegression(unittest.TestCase):
    def test_clipped_photo_does_not_hide_real_spacing_errors(self):
        contract = json.loads((ROOT / 'references/full-poster-contract.json').read_text())
        plan = {'preflight': {'module_boundary_validation': {'enabled': True, 'target_gap_px': 100}}}
        probe = render.build_probe(plan, contract, [])
        probe = probe[probe.index('>') + 1:probe.rindex('</script>')]
        cases = []
        for overflow, gap, passed in [('hidden', 100, True), ('clip', 100, True),
                                      ('hidden', 90, False), ('visible', 100, False)]:
            html = ('<style>body{margin:0}.poster{width:790px}.hero{position:relative;height:100px;'
                    'background:#999;overflow:' + overflow + '}.photo{position:absolute;top:0;height:200px;'
                    'width:100px;background:#444}.package-section{padding-top:' + str(gap) +
                    'px}.copy{height:20px}</style><main class="poster"><section class="hero">'
                    '<div class="photo"></div></section><section class="package-section">'
                    '<div class="copy">套餐</div></section></main>')
            cases.append({'html': html, 'passed': passed, 'name': f'{overflow}/{gap}'})
        runtime = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script = r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
(async()=>{const b=await require(cfg.pw).chromium.launch({headless:true,executablePath:cfg.chrome});
try{const p=await b.newPage(),out=[];for(const c of cfg.cases){await p.setContent(c.html);
await p.addScriptTag({content:cfg.probe});const r=JSON.parse(await p.locator('#full-poster-render-report').textContent());
out.push({errors:r.errors.filter(e=>e.rule==='FP-MODULE-BOUNDARY-GAP-014'&&e.message.includes('hero-package')),
checked:r.checks.includes('hero-package visible boundary gap checked')});}
console.log(JSON.stringify(out));}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1)});
'''
        result = subprocess.run([str(runtime/'bin/node'), '-e', script], input=json.dumps({
            'pw': str(runtime/'node_modules/playwright'), 'probe': probe, 'cases': cases,
            'chrome': os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')}),
            text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        outcomes = json.loads(result.stdout)
        self.assertEqual(len(outcomes), len(cases))
        for case, outcome in zip(cases, outcomes):
            with self.subTest(case=case['name']):
                self.assertEqual(not outcome['errors'], case['passed'], outcome)
                self.assertEqual(outcome['checked'], case['passed'], outcome)

    def test_svg_resource_ownership(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            plan = {'version': 2, 'integrity_contract': {
                'image_assignments': [{'root': '/fixtures/food.svg', 'module': 'package'}]}}
            cases = [('<img src="file:///fixtures/food.svg">', True),
                     ('<img src="file:///fixtures/other.svg">', False),
                     ('<img src="file:///fixtures/food.svg"><img src="file:///fixtures/unowned.svg">', False)]
            (tmp/'plan.json').write_text(json.dumps(plan))
            for html, passed in cases:
                (tmp/'poster.html').write_text(html)
                subprocess.run([sys.executable, str(ROOT/'scripts/validate_integrity_contract.py'),
                                '--plan', str(tmp/'plan.json'), '--html', str(tmp/'poster.html'),
                                '--report', str(tmp/'report.json')], capture_output=True, text=True, check=False)
                report = json.loads((tmp/'report.json').read_text())
                errors = [error for error in report['errors'] if 'image' in error]
                with self.subTest(html=html):
                    self.assertEqual(not errors, passed, errors)


if __name__ == '__main__':
    unittest.main()
