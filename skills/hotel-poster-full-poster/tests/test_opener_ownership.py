import importlib.util
import inspect
import json
import copy
import os
import subprocess
import sys
from pathlib import Path
import unittest


ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import skill_gate_contract as gates
import poster_render_validator as render
import poster_asset_harness as harness
MODULE_VALIDATOR = Path("/__HOTEL_POSTER_SUITE__/agent") / "hooks/poster-module-validator.py"
SPEC = importlib.util.spec_from_file_location("poster_module_validator", MODULE_VALIDATOR)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)


class OpenerOwnershipTests(unittest.TestCase):
    def test_public_opener_rules_are_retired_and_replaced(self):
        full = json.loads((ROOT / 'references/full-poster-contract.json').read_text())
        public = ROOT.parent / 'hotel-poster-public-area'
        discovered, errors = gates.discover({'modules': [{'id': 'public-main', 'asset': str(public / 'assets/style-A-yuemushan.html')}]})
        self.assertEqual(errors, [])
        active, errors = gates.render_rules(gates.frozen_entries(discovered))
        self.assertEqual(errors, [])
        self.assertFalse(any(r['id'].startswith('PUBLIC-OPENER-') for r in active))
        owner = next(r for r in full['rules'] if r['id'] == 'FP-ZONE1-OPENER-009')
        for rule in discovered[0]['contract']['rules']:
            if rule['id'].startswith('PUBLIC-OPENER-'):
                self.assertEqual(rule['status'], 'superseded')
                self.assertIn(rule['id'], owner['supersedes'])

    def test_shared_opener_preflight_pass_and_missing_evidence_fail(self):
        full = json.loads((ROOT / 'references/full-poster-contract.json').read_text())
        opener = {'opener_title_mode': 'semantic-two-line', 'opener_title': {
            'source': '山野庭院度假民宿(山水之间店)', 'display_lines': ['山野庭院度假民宿', '(山水之间店)'],
            'font_size_px': 38, 'font_step_down_reason': 'Measured overflow',
            'font_measurement': {'available_width_px': 710, 'default_width_px': 740, 'selected_width_px': 640}}}
        self.assertEqual(harness.validate_opener_title(opener, full), [])
        broken = copy.deepcopy(opener)
        del broken['opener_title']['font_measurement']
        self.assertTrue(harness.validate_opener_title(broken, full))
        self.assertTrue(harness.validate_opener_title(None, full))
        self.assertTrue(gates.requires_zone1_opener({'modules': [{'id': 'public-main', 'asset': str(ROOT.parent / 'hotel-poster-public-area/assets/style-A-yuemushan.html')}]}))
        self.assertTrue(gates.requires_zone1_opener({'modules': [{'id': 'zone1-main'}]}))
        self.assertFalse(gates.requires_zone1_opener({'modules': [{'id': 'rooms-main'}]}))

    def test_public_opener_browser_pass_and_invalid_title_fail_both_styles(self):
        full = json.loads((ROOT / 'references/full-poster-contract.json').read_text())
        public_asset = ROOT.parent / 'hotel-poster-public-area/assets/style-A-yuemushan.html'
        cases = []
        for theme in ('default', 'oriental'):
            for module_id in ('zone1-main', 'public-main'):
                for variant in ('38-pass', 'semantic-no-parentheses-pass', 'line-height-tight-fail', 'line-height-loose-fail', 'line-height-fixed-small-fail', 'offset-fail',
                                'span-fail', 'address-size-fail', 'gap-fail', 'missing-fail', 'duplicate-fail',
                                *(['parentheses-brackets-fail', 'no-parentheses-brackets-missing-fail', 'middle-parentheses-pass'] if theme == 'oriental' else [])):
                    size = 38 if variant in ('38-pass', 'line-height-fixed-small-fail') else 44
                    lines = ['山野庭院度假民宿', '山水之间的安静居所' if variant in ('semantic-no-parentheses-pass', 'no-parentheses-brackets-missing-fail') else '(山水之间店)']
                    if variant == 'middle-parentheses-pass':
                        lines = ['山野庭院(古城店)', '度假民宿']
                    source = ''.join(lines)
                    plan = {'modules': [{'id': module_id, 'asset': str(public_asset)}], 'preflight': {
                        'poster_style': {'id': theme}, 'zone1': {'opener_title_mode': 'semantic-two-line',
                        'opener_title': {'source': source, 'font_size_px': size}}}}
                    discovered, errors = gates.discover(plan)
                    self.assertEqual(errors, [])
                    rules, errors = gates.render_rules(gates.frozen_entries(discovered))
                    self.assertEqual(errors, [])
                    probe = render.build_probe(plan, full, rules)
                    title = f'<div class="opener__name" data-opener-title-mode="semantic-two-line" data-opener-content-model="canonical-text-v1" data-opener-title-source="{source}">{lines[0]}<br>{lines[1]}</div>'
                    needs_brackets = theme == 'oriental' and '(' not in source
                    if needs_brackets or variant == 'parentheses-brackets-fail':
                        title = title.replace('class="opener__name"', 'class="opener__name" data-oriental-title')
                    if variant == 'no-parentheses-brackets-missing-fail':
                        title = title.replace(' data-oriental-title', '')
                    if variant == 'span-fail':
                        title = title.replace(lines[0] + '<br>', '<span>' + lines[0] + '</span><br>')
                    if variant == 'missing-fail':
                        title = ''
                    if variant == 'duplicate-fail':
                        title += title
                    css = f'''body{{margin:0}}.poster{{width:790px}}.opener__name{{width:710px;margin:0 auto;font:{size}px/1.2 "Songti SC";font-weight:700;text-align:center}}
                    .heading__addr{{font:24px/1.5 "PingFang SC";margin:16px 0 0;text-align:center}}.narrative{{margin-top:48px}}'''
                    css += '[data-oriental-title]::before{content:"["}[data-oriental-title]::after{content:"]"}'
                    css += {'line-height-tight-fail': '.opener__name{line-height:1}',
                            'line-height-loose-fail': '.opener__name{line-height:1.5}',
                            'line-height-fixed-small-fail': '.opener__name{line-height:52.8px}',
                            'offset-fail': '.opener__name{transform:translateX(20px)}',
                            'address-size-fail': '.heading__addr{font-size:32px}',
                            'gap-fail': '.heading__addr{margin-top:26px}'}.get(variant, '')
                    html = f'<style>{css}</style><main class="poster" data-style-variant="{theme}"><div class="heading">{title}<p class="heading__addr">测试地址</p></div><section class="narrative">测试文段</section></main>'
                    cases.append({'id': f'{theme}/{module_id}/{variant}', 'pass': variant.endswith('-pass'),
                                  'html': html, 'probe': probe[probe.index('>') + 1:probe.rindex('</script>')]})
        runtime = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script = r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
const {chromium}=require(cfg.playwright);
(async()=>{const browser=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});
try{const page=await browser.newPage(),results=[];
for(const t of cfg.cases){await page.setContent(t.html);await page.addScriptTag({content:t.probe});
const r=JSON.parse(await page.locator('#full-poster-render-report').textContent());
results.push({id:t.id,pass:t.pass,errors:r.errors.filter(e=>e.rule.startsWith('PUBLIC-OPENER-')||['FP-ZONE1-OPENER-009','FP-ZONE1-OPENER-SPACING-028'].includes(e.rule))});}
console.log(JSON.stringify(results));}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
'''
        run = subprocess.run([str(runtime / 'bin/node'), '-e', script], input=json.dumps({
            'cases': cases, 'playwright': str(runtime / 'node_modules/playwright'),
            'chrome': os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')}),
            capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        results = json.loads(run.stdout)
        self.assertEqual(len(results), len(cases))
        for result in results:
            with self.subTest(case=result['id']):
                self.assertEqual(not result['errors'], result['pass'], result)

    def test_full_poster_contract_supersedes_zone1_opener_rule(self):
        full_contract = json.loads((ROOT / "references/full-poster-contract.json").read_text(encoding="utf-8"))
        zone1_contract = json.loads(
            (Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-zone1-narrative/references/gate-contract.json").read_text(encoding="utf-8")
        )
        full_rule = next(rule for rule in full_contract["rules"] if rule["id"] == "FP-ZONE1-OPENER-009")
        old_rule = next(rule for rule in zone1_contract["rules"] if rule["id"] == "ZONE1-OPENER-ORIENTAL-BRACKET-014")
        self.assertIn(old_rule["id"], full_rule["supersedes"])
        self.assertEqual(old_rule["status"], "superseded")

    def test_zone1_validator_has_no_opener_presentation_rules(self):
        source = inspect.getsource(MODULE.validate_zone1)
        for presentation_rule in (
            "data-opener-title-mode",
            "data-opener-title-source",
            "data-opener-font-step-down-reason",
            "max-width:710px",
            "text-align:center",
        ):
            self.assertNotIn(presentation_rule, source)

    def test_zone1_does_not_require_unconditional_opener_brackets(self):
        for theme in ('default', 'oriental'):
            for name in ('测试酒店', '测试酒店(古城店)'):
                html = f'<section class="oriental-s1" data-style-variant="{theme}" data-zone1-style-variant="{theme}" data-zone1-recipe="oriental-s1-double-landscape"><header class="zone1-opener"><h1 class="opener__name">{name}</h1></header></section>'
                errors = MODULE.validate_zone1(Path('/tmp/zone1-bracket-test.html'), html)
                self.assertFalse(any('必须通过伪元素显示' in error for error in errors), errors)

    def test_narrative_subtitle_brackets_remain_forbidden(self):
        for title in ('<h2 class="section-copy__title">[正文标题]</h2>', '<h2 class="section-copy__title" data-oriental-title>正文标题</h2>'):
            html = f'<section class="oriental-s1" data-zone1-recipe="oriental-s1-double-landscape" data-style-variant="oriental" data-zone1-style-variant="oriental">{title}</section>'
            errors = MODULE.validate_zone1(Path('/tmp/zone1-bracket-test.html'), html)
            self.assertTrue(any('文段小标题不得添加括号' in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
