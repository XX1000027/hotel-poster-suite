import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2] / 'hotel-poster-full-poster'
sys.path.insert(0, str(ROOT / 'scripts'))
import validate_integrity_contract as integrity
import poster_render_validator as render

ASSET = Path(__file__).resolve().parents[1] / 'assets/zone1-oriental-s1-double-landscape.html'
RULE = 'ZONE1-ORIENTAL-SIDE-COPY-017'
CONTENT = {'opener': {'hotel_name': '古城宽隅酒店', 'address': '丽江古城区'},
           'zone1': {'sections': [{'id': 's1', 'body': '月洞门后的静谧庭院，石阶上的落叶。'}]}}

def plan():
    return {'modules': [{'id': 'zone1-s1', 'section_id': 's1', 'asset': str(ASSET)}],
            '_content_contract': CONTENT,
            'integrity_contract': {'module_copy_contract': {'zone1': {
                'source_literals': ['丽江古城区', CONTENT['zone1']['sections'][0]['body']],
                'structural_literals': [],
                'semantic_side_labels': [
                    {'section_id': 's1', 'side': 'left', 'text': '古城', 'source_quote': '丽江古城区', 'reason': '地理语义'},
                    {'section_id': 's1', 'side': 'right', 'text': '院落', 'source_quote': '静谧庭院', 'reason': '庭院同义空间词'},
                ]}}}}

def markup(left='古<br>城', right='院<br>落', recipe='oriental-s1-double-landscape', sid='s1'):
    return f'<main class="poster" data-copy-module="zone1"><section data-zone1-recipe="{recipe}" data-zone1-section-id="{sid}"><div class="side side--left"><p class="side__title">{left}</p></div><div class="side side--right"><p class="side__title">{right}</p></div></section></main>'

class SideCopyTests(unittest.TestCase):
    def test_side_copy_plan_pass_and_fail(self):
        self.assertEqual(integrity.zone1_side_copy_plan_errors(plan(), CONTENT), [])
        for field, value in [('text', '宽'), ('source_quote', '原文没有这个词'), ('reason', ''), ('section_id', 's2')]:
            with self.subTest(field=field):
                p = plan(); p['integrity_contract']['module_copy_contract']['zone1']['semantic_side_labels'][0][field] = value
                self.assertTrue(integrity.zone1_side_copy_plan_errors(p, CONTENT))
        p = plan(); labels = p['integrity_contract']['module_copy_contract']['zone1']['semantic_side_labels']
        labels[0]['text'], labels[1]['text'] = '古城', '宽隅'
        self.assertTrue(integrity.zone1_side_copy_plan_errors(p, CONTENT))
        p = plan(); p['modules'][0]['asset'] = str(ASSET.with_name('zone1-double-landscape-stack.html'))
        p['integrity_contract'] = {}
        self.assertEqual(integrity.zone1_side_copy_plan_errors(p, CONTENT), [])

    def test_static_phrase_pass_and_fail(self):
        cfg = plan()['integrity_contract']['module_copy_contract']
        self.assertEqual(integrity.validate_module_copy_contract(cfg, markup()), [])
        self.assertEqual(integrity.validate_module_copy_contract(cfg, markup(right='<span>院</span><span>落</span>')), [])
        for html in [markup('宽', '隅'), markup(right='落<br>院'), markup('院<br>落', '古<br>城'), markup(sid='s2')]:
            self.assertTrue(integrity.validate_module_copy_contract(cfg, html))
        # Both characters occur separately in source; the combined phrase is
        # not thereby authorized. Without its scoped derivation it must fail.
        p = copy.deepcopy(cfg); p['zone1']['semantic_side_labels'] = []
        self.assertTrue(integrity.validate_module_copy_contract(p, markup()))

    def test_side_copy_browser_pass_and_fail(self):
        contract = json.loads((ASSET.parents[1] / 'references/gate-contract.json').read_text())
        rules = [dict(r, skill='hotel-poster-zone1-narrative') for r in contract['rules'] if r['id'] == RULE]
        cases = []
        def add(name, p, html, fails):
            probe = render.build_probe(p, {}, rules)
            cases.append({'name': name, 'html': html, 'fails': fails, 'probe': probe[probe.index('>') + 1:probe.rindex('</script>')]})
        add('whole-phrase-pass', plan(), markup(), False)
        add('inline-spans-pass', plan(), markup(right='<span>院</span><span>落</span>'), False)
        add('single-character-fail', plan(), markup('宽', '隅'), True)
        add('whole-word-fail', plan(), markup(right='落<br>院'), True)
        add('swapped-sides-fail', plan(), markup('院<br>落', '古<br>城'), True)
        add('wrong-section-fail', plan(), markup(sid='s2'), True)
        add('missing-root-fail', plan(), '<main class="poster"></main>', True)
        p = plan(); p['integrity_contract']['module_copy_contract']['zone1']['semantic_side_labels'] = []
        add('individual-characters-are-not-evidence-fail', p, markup(), True)
        p = plan(); p['integrity_contract']['module_copy_contract']['zone1']['semantic_side_labels'][1]['source_quote'] = '不存在的原文'
        add('false-evidence-fail', p, markup(), True)
        for theme in ('default', 'oriental'):
            p = plan(); p['modules'][0]['asset'] = str(ASSET.with_name('zone1-double-landscape-stack.html'))
            p['integrity_contract']['module_copy_contract']['zone1']['semantic_side_labels'] = []
            p['_content_contract'] = {'copy': '春秋'}
            p['integrity_contract']['module_copy_contract']['zone1']['source_literals'] = ['春秋']
            add('other-layout-' + theme + '-pass', p, markup('春', '秋', recipe='layout-landscape-stack').replace('<main ', f'<main data-style-variant="{theme}" '), False)
        runtime = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script = '''const c=JSON.parse(require('fs').readFileSync(0,'utf8'));
(async()=>{const b=await require(c.pw).chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--no-sandbox']});try{const p=await b.newPage(), out=[];for(const t of c.cases){await p.setContent(t.html);await p.addScriptTag({content:t.probe});const r=JSON.parse(await p.locator('#full-poster-render-report').textContent());out.push({name:t.name,errors:r.errors.filter(e=>[c.rule,'FP-CONTENT-PROVENANCE-016'].includes(e.rule))});}console.log(JSON.stringify(out));}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});'''
        run = subprocess.run([str(runtime / 'bin/node'), '-e', script], input=json.dumps({'pw': str(runtime / 'node_modules/playwright'), 'rule': RULE, 'cases': cases}), text=True, capture_output=True, timeout=50)
        self.assertEqual(run.returncode, 0, run.stderr)
        results = json.loads(run.stdout); self.assertEqual(len(results), len(cases))
        for case, result in zip(cases, results):
            with self.subTest(case=case['name']): self.assertEqual(bool(result['errors']), case['fails'], result)

if __name__ == '__main__': unittest.main()
