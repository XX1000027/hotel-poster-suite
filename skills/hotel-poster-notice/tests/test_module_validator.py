import importlib.util
from pathlib import Path
import re
import json
import sys
import subprocess
import unittest


VALIDATOR = Path("/__HOTEL_POSTER_SUITE__/agent") / "hooks/poster-module-validator.py"
SPEC = importlib.util.spec_from_file_location("poster_module_validator", VALIDATOR)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)
FULL_ROOT = Path(__file__).resolve().parents[2] / 'hotel-poster-full-poster'
sys.path.insert(0, str(FULL_ROOT / 'scripts'))
import parse_wireframe_unified as parser
import poster_render_validator as render


class NoticeModuleValidatorTests(unittest.TestCase):
    def setUp(self):
        self.asset = Path(__file__).parents[1] / "assets/notice-yuemushan.html"
        self.html = MODULE.read_html(self.asset)

    def test_canonical_notice_asset_passes(self):
        self.assertEqual(MODULE.validate_notice(self.asset, self.html), [])

    def test_missing_flex_hanging_indent_is_rejected(self):
        broken = re.sub(
            r"(\.item\s*\{[^}]*)display\s*:\s*flex",
            r"\1display:block",
            self.html,
            count=1,
            flags=re.DOTALL,
        )
        errors = MODULE.validate_notice(self.asset, broken)
        self.assertTrue(any("hanging indent" in error for error in errors))

    def test_notice_ascii_pass_and_fullwidth_fail_in_both_styles(self):
        for style in ('default', 'oriental'):
            with self.subTest(style=style):
                html = self.html.replace('class="poster"', f'class="poster" data-style-variant="{style}"')
                self.assertEqual(MODULE.validate_notice(self.asset, html), [])
                broken = html.replace('(', '（').replace(')', '）')
                self.assertTrue(any('半角括号' in e for e in MODULE.validate_notice(self.asset, broken)))

    def test_parser_uses_existing_contract_sentence(self):
        contract = json.loads((Path(__file__).parents[1] / 'references/gate-contract.json').read_text())
        expected = next(r['assert']['required_content'] for r in contract['rules'] if r['id'] == 'NOTICE-REQUIRED-REFUND-TAIL-005')
        self.assertEqual(parser.REQUIRED_NOTICE_REFUND_TEXT, expected)
        self.assertNotRegex(expected, '[（）]')

    def test_parser_normalizes_without_duplicating_refund(self):
        fixed = parser.REQUIRED_NOTICE_REFUND_TEXT
        for source in (fixed, fixed.replace('(', '（').replace(')', '）'), parser.REQUIRED_NOTICE_REFUND_PREFIX):
            with self.subTest(source=source):
                result = parser.ensure_required_notice_refund_tail([{'tag': '退改规则', 'content': source}])
                self.assertEqual(result[-1]['content'], fixed)
                self.assertEqual(result[-1]['content'].count('本套餐支持'), 1)

    def test_parser_defaults_and_preserves_other_source_copy(self):
        result = parser.ensure_required_notice_refund_tail([{'tag': '入住人数', 'content': '儿童（12岁以下）', 'raw': '儿童（12岁以下）'}])
        self.assertEqual(result[0]['content'], '儿童(12岁以下)')
        self.assertEqual(result[0]['raw'], '儿童（12岁以下）')
        self.assertEqual(result[-1]['content'], parser.REQUIRED_NOTICE_REFUND_TEXT)
        self.assertEqual(result[-1]['source_kind'], 'required-default')

    def test_parser_preserves_additional_refund_information(self):
        result = parser.ensure_required_notice_refund_tail([{'tag': '退改规则', 'content': '请提前联系（酒店）'}])
        self.assertTrue(result[-1]['content'].startswith('请提前联系(酒店)；'))
        self.assertTrue(result[-1]['content'].endswith(parser.REQUIRED_NOTICE_REFUND_TEXT))

    def test_refund_render_pass_and_fail_in_both_styles(self):
        rule_id = 'NOTICE-REQUIRED-REFUND-TAIL-005'
        contract = json.loads((Path(__file__).parents[1] / 'references/gate-contract.json').read_text())
        rules = [dict(r, skill='hotel-poster-notice') for r in contract['rules'] if r['id'] == rule_id]
        probe = render.build_probe({}, {}, rules)
        fixed = parser.REQUIRED_NOTICE_REFUND_TEXT
        cases = []
        for style in ('default', 'oriental'):
            for name, text, fails in [
                ('ascii-pass', fixed, False),
                ('split-ascii-pass', fixed.replace('(', '<span aria-hidden="true">(</span>').replace(')', '<span aria-hidden="true">)</span>'), False),
                ('fullwidth-fail', fixed.replace('(', '（').replace(')', '）'), True),
                ('missing-tail-fail', parser.REQUIRED_NOTICE_REFUND_PREFIX, True),
            ]:
                cases.append({'name': style + '-' + name, 'fails': fails,
                              'html': f'<main data-style-variant="{style}"><div class="notice-list"><div class="item"><span class="tag">【退改规则】</span><span class="content">{text}</span></div></div></main>'})
        runtime = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script = '''const c=JSON.parse(require('fs').readFileSync(0,'utf8'));
(async()=>{const b=await require(c.pw).chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--no-sandbox']});
try{const p=await b.newPage(),out=[];for(const t of c.cases){await p.setContent(t.html);await p.addScriptTag({content:c.probe});const r=JSON.parse(await p.locator('#full-poster-render-report').textContent());out.push({name:t.name,fails:r.errors.some(e=>e.rule===c.rule)});}console.log(JSON.stringify(out));}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});'''
        run = subprocess.run([str(runtime / 'bin/node'), '-e', script], input=json.dumps({
            'pw': str(runtime / 'node_modules/playwright'), 'cases': cases, 'rule': rule_id,
            'probe': probe[probe.index('>') + 1:probe.rindex('</script>')]}), text=True, capture_output=True, timeout=45)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout), [{'name': c['name'], 'fails': c['fails']} for c in cases])


if __name__ == "__main__":
    unittest.main()
