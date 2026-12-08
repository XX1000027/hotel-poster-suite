"""Exercise the production browser probe, including absent and mixed families."""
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
PRICE = 'PACKAGE-B-PRICE-SEMANTICS-030'
TOKENS = 'PACKAGE-B-ROOM-TOKEN-WRAP-031'
SPACE = 'PACKAGE-B-MULTILINE-BREATHING-032'
RULE_IDS = {PRICE, TOKENS, SPACE}


def planned(group, layout, variant):
    return {'id': 'package-' + group, 'package_group': group,
            'package_family': {'layout': layout, 'variant': variant}}


def b_html(group='b', variant='oriental'):
    cell = 'oriental-cell' if variant == 'oriental' else 'cell--room'
    paragraph = ' class="oriental-room"' if variant == 'oriental' else ''
    return f'''<section data-package-group="{group}" data-layout="B" data-package-style="{variant}">
      <p class="oriental-price"><span class="oriental-price__stay">2晚</span><span class="oriental-price__number">798</span><span class="oriental-price__unit">元起</span></p>
      <div class="{cell}"><p{paragraph}><span class="room-token">大床房</span><span class="room-token">双床房</span></p></div>
    </section>'''


class PackageRuleScopeTests(unittest.TestCase):
    def test_package_b_scope_browser_cases(self):
        contract = json.loads((PACKAGE / 'references/gate-contract.json').read_text())
        rules = [dict(rule, skill='hotel-poster-package') for rule in contract['rules']
                 if rule['id'] in RULE_IDS]
        self.assertEqual(len(rules), 3)
        cases = []

        def add(name, modules, html, errors=(), skipped=()):
            probe = render.build_probe({'modules': modules}, {}, rules)
            cases.append({'name': name, 'html': html, 'errors': sorted(errors),
                          'skipped': sorted(skipped),
                          'probe': probe[probe.index('>') + 1:probe.rindex('</script>')]})

        for variant, asset in [('default', 'package-A-yuemushan.html'),
                               ('oriental', 'oriental/package-A-oriental.html')]:
            add('actual-A-' + variant, [planned('asset-demo', 'A', variant)],
                (PACKAGE / 'assets' / asset).read_text(), skipped=RULE_IDS)
        for variant in ('default', 'oriental'):
            modules = [planned('b', 'B', variant)]
            price_active = variant == 'oriental'
            active = RULE_IDS if price_active else {TOKENS, SPACE}
            skipped = () if price_active else (PRICE,)
            add('B-pass-' + variant, modules, b_html(variant=variant), skipped=skipped)
            add('B-missing-root-' + variant, modules, '', active, skipped)
            add('B-missing-children-' + variant, modules,
                f'<section data-package-group="b" data-layout="B" data-package-style="{variant}"></section>', active, skipped)
            add('B-removed-layout-' + variant, modules,
                b_html(variant=variant).replace('data-layout="B"', ''), active, skipped)
            add('B-bad-token-' + variant, modules,
                b_html(variant=variant).replace('<span class="room-token">大床房</span>', '大床房'), (TOKENS,), skipped)
            add('B-too-tight-' + variant, modules,
                b_html(variant=variant).replace('class="oriental-cell"' if price_active else 'class="cell--room"',
                    ('class="oriental-cell"' if price_active else 'class="cell--room"') + ' style="padding:0"'), (SPACE,), skipped)
            add('B-token-overflow-' + variant, modules,
                b_html(variant=variant).replace('大床房', '很长的房型名称' * 30), (TOKENS,), skipped)
        actual = (PACKAGE / 'assets/oriental/package-B-oriental.html').read_text()
        add('actual-B-oriental', [planned('asset-demo', 'B', 'oriental')], actual)
        add('actual-B-oriental-plain-overflow', [planned('asset-demo', 'B', 'oriental')],
            actual.replace('福履双床房', '很长的房型名称' * 30), (TOKENS,))
        add('actual-B-oriental-removed-room', [planned('asset-demo', 'B', 'oriental')],
            actual.replace('class="oriental-room"', 'class="removed-room"'), (TOKENS, SPACE))
        add('B-bare-stay', [planned('b', 'B', 'oriental')],
            b_html().replace('class="oriental-price__stay"', ''), (PRICE,))
        add('A-and-B-pass', [planned('a', 'A', 'oriental'), planned('b', 'B', 'oriental')],
            '<section data-package-group="a" data-layout="A">A</section>' + b_html())
        add('other-group-cannot-satisfy-missing-B',
            [planned('b', 'B', 'oriental'), planned('b2', 'B', 'oriental')], b_html('b2'), RULE_IDS)
        add('misplaced-B-children-cannot-satisfy-group', [planned('b', 'B', 'oriental')],
            '<section data-package-group="b" data-layout="B" data-package-style="oriental">' + b_html('nested') + '</section>', RULE_IDS)
        runtime = pathlib.Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script = r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
const {chromium}=require(cfg.playwright);
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});
 try{
  const page=await browser.newPage(),results=[];
  for(const test of cfg.cases){
   await page.setContent(test.html);
   if(!test.name.startsWith('actual-B-')) await page.addStyleTag({content:'.cell--room,.oriental-cell{width:300px;padding:20px}.cell--room p,.oriental-room{margin:0}.room-token{display:block;white-space:nowrap;line-height:30px}.oriental-price__stay,.oriental-price__unit{font-size:30px;line-height:30px}.oriental-price__number{font-size:40px;line-height:36px}'});
   await page.addScriptTag({content:test.probe});
   const report=JSON.parse(await page.locator('#full-poster-render-report').textContent());
   results.push({name:test.name,errors:[...new Set(report.errors.filter(e=>cfg.ids.includes(e.rule)).map(e=>e.rule))].sort(),
    skipped:cfg.ids.filter(id=>report.checks.some(c=>c.includes(id+' not-applicable:'))).sort()});
  }
  console.log(JSON.stringify(results));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
'''
        payload = {'cases': cases, 'ids': sorted(RULE_IDS),
                   'playwright': str(runtime / 'node_modules/playwright'),
                   'chrome': os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')}
        run = subprocess.run([str(runtime / 'bin/node'), '-e', script], input=json.dumps(payload),
                             text=True, capture_output=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        results = json.loads(run.stdout)
        self.assertEqual(len(results), len(cases))
        for case, result in zip(cases, results):
            with self.subTest(case=case['name']):
                self.assertEqual(result['errors'], case['errors'], result)
                self.assertEqual(result['skipped'], case['skipped'], result)


if __name__ == '__main__':
    unittest.main()
