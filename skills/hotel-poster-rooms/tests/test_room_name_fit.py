"""Exercise the actual render-validator probe for both room themes in Chrome."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

SKILLS = Path(__file__).resolve().parents[2]
SCRIPTS = SKILLS / "hotel-poster-full-poster/scripts"
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location("rooms_fit_render", SCRIPTS / "poster_render_validator.py")
RENDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RENDER)
RULE = next(rule for rule in json.loads((SKILLS / "hotel-poster-rooms/references/gate-contract.json").read_text())["rules"] if rule["id"] == "ROOMS-NAME-FIT-015")
RULE = dict(RULE, skill="hotel-poster-rooms")
CROP_RULE = next(rule for rule in json.loads((SKILLS / "hotel-poster-rooms/references/gate-contract.json").read_text())["rules"] if rule["id"] == "ROOMS-BOTTOM-ALIGN-006")
CROP_RULE = dict(CROP_RULE, skill="hotel-poster-rooms")
RUNTIME = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/node"


class RoomNameRuleLoadingTests(unittest.TestCase):
    def test_replaced_fixed_size_rule_is_frozen_but_not_executed(self):
        import skill_gate_contract as gate
        path = SKILLS / "hotel-poster-rooms/references/gate-contract.json"
        contract = json.loads(path.read_text())
        items = [dict(skill="hotel-poster-rooms", path=str(path), sha256=gate.sha256(path), contract=contract)]
        frozen = gate.frozen_entries(items)
        self.assertIn("ROOMS-NAME-SIZE-003", frozen[0]["rule_ids"])
        rules, errors = gate.render_rules(frozen)
        self.assertEqual(errors, [])
        self.assertNotIn("ROOMS-NAME-SIZE-003", [r["id"] for r in rules])
        self.assertIn("ROOMS-NAME-FIT-015", [r["id"] for r in rules])
        self.assertNotIn("ROOMS-NAME-SIZE-003", gate.coverage(items)["skills"][0]["rule_ids"])

NODE_TEST = r"""
const fs = require('fs');
const cfg = JSON.parse(fs.readFileSync(0, 'utf8'));
const {chromium} = require(cfg.playwright);
(async () => {
  const browser = await chromium.launch({headless:true, executablePath:cfg.chrome, args:['--no-sandbox']});
  const page = await browser.newPage();
  const results = [];
  try {
    for (const theme of ['default','oriental']) {
      for (const test of cfg.cases) {
        await page.goto(cfg.origin);
        await page.setContent(`<style>
          @font-face{font-family:SkyHeartTest;src:url('${cfg.font}')}
          *{box-sizing:border-box;margin:0;padding:0}.poster{width:790px}
          .room__header{display:flex;align-items:center;justify-content:space-between;padding:0 22px 0 20px;width:710px;min-height:72px}
          .room__name{font-family:${theme === 'oriental' ? 'SkyHeartTest' : '"ChillDINGothic","寒蝉德黑体","Helvetica Neue",Arial,sans-serif'};font-weight:${theme === 'oriental' ? 400 : 500};font-size:32px;line-height:1.2;letter-spacing:.02em;white-space:nowrap}
          .room__meta{font:400 22px/1.2 "PingFang SC",sans-serif;white-space:nowrap}
          [data-bg]{width:100px;height:100px;background-position:center bottom}
          </style><main class="poster" ${theme === 'oriental' ? 'data-style-variant="oriental"' : ''}>
          <header class="room__header"><h3 class="room__name">稚梦丨治愈零感亲子房</h3><p class="room__meta">1张1.8米大床和1张1.35米单人床｜37m²</p></header><div class="room__main" data-bg></div><div class="room__pair"><div data-bg></div><div data-bg></div></div></main>`);
        await page.evaluate(() => document.fonts.ready);
        await page.evaluate(test => {
          const h=document.querySelector('.room__header'), n=h.firstElementChild, m=h.lastElementChild;
          n.style.fontSize=test.fitting+'px';
          // Set a measured input capacity that admits fitting, but not its next larger step.
          h.style.width=(n.getBoundingClientRect().width+m.getBoundingClientRect().width+42+12+0.75)+'px';
          n.style.fontSize=test.actual+'px';
          if(test.stack) {h.style.flexDirection='column';h.style.rowGap='12px'}
          if(test.smallMeta) m.style.fontSize='20px';
          if(test.clip) {n.style.minWidth='0';n.style.overflow='hidden'}
          if(test.crop==='late-center') {
            const style=document.createElement('style');
            style.textContent='.room__main,.room__pair>div{background-position:center}';
            document.head.appendChild(style);
          }
          if(test.crop==='inline-top') document.querySelector('.room__main').style.backgroundPosition='center top';
          if(test.crop==='shorthand-reset') document.querySelector('.room__main').style.background='none';
        }, test);
        await page.addScriptTag({content:cfg.probe});
        const report=await page.locator('#full-poster-render-report').textContent();
        const errors=JSON.parse(report).errors.filter(e=>['ROOMS-NAME-FIT-015','ROOMS-BOTTOM-ALIGN-006'].includes(e.rule));
        results.push({theme, test:test.id, errors});
      }
    }
    console.log(JSON.stringify(results));
  } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
"""


class RoomNameFitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        probe = RENDER.build_probe({}, {}, [RULE, CROP_RULE])
        probe = probe[probe.index('>') + 1:probe.rindex('</script>')]
        cases = [dict(id=f"pass-{size}", fitting=size, actual=size) for size in (32, 30, 28, 26)] + [
            dict(id="unnecessary", fitting=32, actual=26),
            dict(id="overflow", fitting=26, actual=32),
            dict(id="stack", fitting=26, actual=26, stack=True),
            dict(id="below-minimum", fitting=24, actual=24),
            dict(id="small-meta", fitting=26, actual=26, smallMeta=True),
            dict(id="clipping", fitting=26, actual=32, clip=True),
            dict(id="crop-late-center", fitting=32, actual=32, crop="late-center"),
            dict(id="crop-inline-top", fitting=32, actual=32, crop="inline-top"),
            dict(id="crop-shorthand-reset", fitting=32, actual=32, crop="shorthand-reset"),
        ]
        payload = dict(probe=probe, cases=cases,
            playwright=str(RUNTIME / "node_modules/playwright"),
            chrome=os.environ.get("CHROME_PATH", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            origin=(SKILLS / "hotel-poster-rooms/assets/oriental/rooms-reference.html").as_uri(),
            font=(SKILLS / "hotel-poster-package/assets/SkyHeartClearSerifSC-Regular.ttf").as_uri())
        run = subprocess.run([str(RUNTIME / "bin/node"), "-e", NODE_TEST], input=json.dumps(payload), text=True, capture_output=True, timeout=60)
        if run.returncode:
            raise RuntimeError(f"Browser test environment/probe failed, not a rule result: {run.stderr}")
        cls.results = json.loads(run.stdout)

    def check_cases(self, ids, expected_pass):
        for result in self.results:
            if result["test"] in ids:
                with self.subTest(theme=result["theme"], case=result["test"]):
                    self.assertEqual(not result["errors"], expected_pass, result)

    def test_default_and_oriental_largest_fitting_size_pass(self):
        self.check_cases([f"pass-{size}" for size in (32, 30, 28, 26)], True)

    def test_unnecessary_shrink_fails(self):
        self.check_cases(["unnecessary"], False)

    def test_overflow_and_stacked_header_fail(self):
        self.check_cases(["overflow", "stack", "clipping"], False)

    def test_below_minimum_and_small_metadata_fail(self):
        self.check_cases(["below-minimum", "small-meta"], False)

    def test_existing_crop_gate_catches_cascade_overrides(self):
        for result in self.results:
            if result["test"].startswith('crop-'):
                with self.subTest(theme=result["theme"], case=result["test"]):
                    self.assertTrue(any(error['rule'] == 'ROOMS-BOTTOM-ALIGN-006' for error in result['errors']), result)


class OrientalHeaderColorTests(unittest.TestCase):
    def test_coverage_reads_header_background_not_text_color(self):
        probe = RENDER.build_probe({'preflight': {'poster_style': {'id': 'oriental'}}}, {}, [])
        probe = probe[probe.index('>') + 1:probe.rindex('</script>')]
        script = r"""
const fs=require('fs');const cfg=JSON.parse(fs.readFileSync(0,'utf8'));
const {chromium}=require(cfg.playwright);
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});
 const page=await browser.newPage();const results=[];
 try{
  for(const test of cfg.cases){
   await page.setContent(`<style>*{box-sizing:border-box;margin:0}.room__header{width:710px;height:72px;background:${test.background};color:${test.text}}.room__photos{width:710px;height:400px}</style>
    <main class="poster" data-style-variant="oriental"><section class="package-section"><div data-package-group="test"></div></section><div class="rooms"><article class="room"><header class="room__header">测试房型</header><div class="room__photos"></div></article></div></main>`);
   await page.addScriptTag({content:cfg.probe});
   const report=JSON.parse(await page.locator('#full-poster-render-report').textContent());
   results.push({id:test.id,coverage:report.oriental_coverage.rooms,
    errors:report.errors.filter(e=>e.rule==='FP-ORIENTAL-MODULE-COVERAGE-026'&&e.message.startsWith('rooms Oriental coverage'))});
  }
  console.log(JSON.stringify(results));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
"""
        cases = [
            dict(id='ink-background-white-text', background='#25150a', text='#fff'),
            dict(id='wrong-background-white-text', background='#eee', text='#fff'),
            dict(id='wrong-background-ink-text', background='#eee', text='#25150a'),
        ]
        payload = dict(probe=probe, cases=cases, playwright=str(RUNTIME / 'node_modules/playwright'),
            chrome=os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'))
        run = subprocess.run([str(RUNTIME / 'bin/node'), '-e', script], input=json.dumps(payload), text=True, capture_output=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        results = json.loads(run.stdout)
        self.assertEqual(len(results), 3)
        for index, result in enumerate(results):
            with self.subTest(case=result['id']):
                self.assertEqual(result['coverage'], dict(passed=1 if index == 0 else 0, total=1))
                self.assertEqual(bool(result['errors']), index != 0)


if __name__ == '__main__':
    unittest.main()
