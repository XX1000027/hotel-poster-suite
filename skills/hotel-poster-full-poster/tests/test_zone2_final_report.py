"""Targeted browser regression for the reported Zone2 count/load failures."""
import json, os, subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_render_validator as render

class Zone2FinalReportTests(unittest.TestCase):
    def test_existing_item_structures_and_image_readiness(self):
        rules = json.loads((ROOT.parent / 'hotel-poster-zone2-facilities/references/gate-contract.json').read_text())['rules']
        rules = [dict(r, skill='zone2') for r in rules if r['id'] in ['ZONE2-CROP-004','ZONE2-SEMANTICS-005']]
        cases=[]
        for theme in ('default','oriental'):
            for nested in (False, True):
                for mode in ('pass','delayed','missing','crop','count','label'):
                    cell='<div class="cell" data-zone2-item-id="one"><img src="https://test.local/'+mode+'.svg"><span class="label">'+('错名' if mode=='label' else '餐厅')+'</span></div>'
                    content='<div data-zone2-layout="F1">'+cell+'</div>'
                    if nested: content='<section data-zone2-item-id="s1">'+content+'</section>'
                    plan={'_content_contract':{'zone2':{'items':[{'name':'餐厅','photo_count':2 if mode=='count' else 1,'render_label':True,'semantic_role':'facility_item'}]}}}
                    probe=render.build_probe(plan, {}, rules)
                    cases.append({'name':f'{theme}-{nested}-{mode}', 'fails':mode in ('missing','crop','count','label'),
                        'html':f'<style>img{{width:200px;height:100px;object-fit:cover}}</style><div class="poster" data-style-variant="{theme}"><div class="zone2">{content}</div></div>',
                        'probe':probe[probe.index('>')+1:probe.rindex('</script>')]})
        runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script=r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
(async()=>{const b=await require(cfg.pw).chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});try{
const p=await b.newPage();await p.route('https://test.local/**',async r=>{let u=r.request().url();if(u.includes('delayed'))await new Promise(x=>setTimeout(x,200));if(u.includes('missing'))return r.abort();await r.fulfill({contentType:'image/svg+xml',body:`<svg xmlns="http://www.w3.org/2000/svg" width="200" height="${u.includes('crop')?400:100}"><rect width="200" height="400" fill="red"/></svg>`})});
let out=[];for(const c of cfg.cases){await p.setContent(c.html,{waitUntil:'domcontentloaded'});await p.addScriptTag({content:c.probe});const r=JSON.parse(await p.locator('#full-poster-render-report').textContent());out.push(r.errors.filter(e=>e.rule==='ZONE2-CROP-004'||e.rule==='ZONE2-SEMANTICS-005'))}console.log(JSON.stringify(out));
}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});
'''
        r=subprocess.run([str(runtime/'bin/node'),'-e',script],input=json.dumps({'cases':cases,'pw':str(runtime/'node_modules/playwright'),'chrome':os.environ['CHROME_PATH']}),text=True,capture_output=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stderr)
        for c,e in zip(cases,json.loads(r.stdout)):
            with self.subTest(case=c['name']):self.assertEqual(bool(e),c['fails'],e)

if __name__=='__main__':unittest.main()
