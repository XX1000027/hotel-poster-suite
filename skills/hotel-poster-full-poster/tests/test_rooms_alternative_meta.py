"""Test both source semantics and retained two-line geometry in the browser."""
import copy
import json
import os
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
ROOMS = ROOT.parent / 'hotel-poster-rooms'
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_render_validator as render


class AlternativeMetaTests(unittest.TestCase):
    def test_alternative_meta_browser_cases(self):
        contract = json.loads((ROOMS/'references/gate-contract.json').read_text())
        rule = next(dict(r, skill='hotel-poster-rooms') for r in contract['rules'] if r['id']=='ROOMS-LONG-META-011')
        asset = (ROOMS/'assets/room-meta-long-parenthetical.html').read_text()
        cases=[]
        for theme in ('default','oriental'):
            for mode in ('pass','parenthetical','unmarked','wrong-bed','wrong-area','missing-source','ambiguous','other-room','wrong-divider','wrong-align','unknown-kind'):
                content = asset.replace('床型主句','1张1.5m大床').replace('(括号补充说明)','或1张1.2m单人床').replace('49m²','38m²')
                content = content.replace('<p class=', '<p data-room-meta-content="alternative-beds" class=')
                source={'name':'家庭房','source_group':'family','meta':'1张1.5m大床或1张1.2m单人床｜38m²'}
                records=[source]
                if mode=='parenthetical':
                    content=content.replace(' data-room-meta-content="alternative-beds"','').replace('或1张1.2m单人床','(部分房间另配单人床)')
                if mode=='unmarked':content=content.replace(' data-room-meta-content="alternative-beds"','')
                if mode=='wrong-bed':content=content.replace('或1张1.2m单人床','或1张1.8m大床')
                if mode=='wrong-area':content=content.replace('38m²','50m²')
                if mode=='missing-source':records=[]
                if mode=='ambiguous':records=[source,copy.deepcopy(source)]
                if mode=='other-room':records=[dict(source,source_group='another')]
                if mode=='wrong-divider':content=content.replace('height:52px','height:20px')
                if mode=='wrong-align':content=content.replace('align-items:flex-end','align-items:flex-start')
                if mode=='unknown-kind':content=content.replace('data-room-meta-content="alternative-beds"','data-room-meta-content="anything"')
                plan={'modules':[], 'preflight':{'poster_style':{'id':theme}}, '_content_contract':{'rooms':records}}
                probe=render.build_probe(plan,{},[rule])
                html=f'''<style>.room__header{{display:flex;justify-content:space-between;align-items:center;width:1000px}}.room__name{{font-size:26px}}.room__meta{{font-size:22px;color:#5d453e}}</style><article data-room-source-group="family"><header class="room__header"><h3 class="room__name">家庭房</h3>{content}</header></article>'''
                cases.append(dict(name=theme+'-'+mode,html=html,passed=mode in ('pass','parenthetical'),probe=probe[probe.index('>')+1:probe.rindex('</script>')]))
        runtime=pathlib.Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script=r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));const {chromium}=require(cfg.playwright);
(async()=>{const browser=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});
try{const page=await browser.newPage(),results=[];for(const t of cfg.cases){await page.setContent(t.html);await page.addScriptTag({content:t.probe});
const report=JSON.parse(await page.locator('#full-poster-render-report').textContent());results.push({name:t.name,errors:report.errors.filter(e=>e.rule==='ROOMS-LONG-META-011')});}
console.log(JSON.stringify(results));}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
'''
        run=subprocess.run([str(runtime/'bin/node'),'-e',script],input=json.dumps(dict(cases=cases,playwright=str(runtime/'node_modules/playwright'),chrome=os.environ.get('CHROME_PATH','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'))),text=True,capture_output=True,timeout=60)
        self.assertEqual(run.returncode,0,run.stderr)
        results=json.loads(run.stdout);self.assertEqual(len(results),len(cases))
        for case,result in zip(cases,results):
            with self.subTest(case=case['name']):self.assertEqual(not result['errors'],case['passed'],result)


if __name__=='__main__':unittest.main()
