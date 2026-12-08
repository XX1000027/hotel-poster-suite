"""Exercise the production Rooms geometry probe in both themes."""
import json, os, subprocess, sys, unittest
from pathlib import Path
ROOT=Path(__file__).parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import poster_render_validator as render

class StackRenderTests(unittest.TestCase):
    def test_stack_geometry_both_themes(self):
        rules=json.loads((ROOT.parent/'hotel-poster-rooms/references/gate-contract.json').read_text())['rules']
        rules=[dict(r,skill='rooms') for r in rules if r['id'] in ['ROOMS-COMPUTED-LAYOUT-014','ROOMS-BOTTOM-ALIGN-006']]
        probe=render.build_probe({}, {}, rules)
        probe=probe[probe.index('>')+1:probe.rindex('</script>')]
        asset=(ROOT.parent/'hotel-poster-rooms/assets/standard/rooms-standard.html').read_text()
        cases=[]
        for theme in ['default','oriental']:
            for mode in ['pass','height','gap','horizontal','missing','crop-anchor']:
                html=asset.replace('<body>',f'<body data-style-variant="{theme}">')
                css={'pass':'','height':'.room__stack>div{height:223px}',
                     'gap':'.room__stack{gap:0}', 'horizontal':'.room__stack{flex-direction:row}',
                     'crop-anchor':'.room__stack>div{background-position:center top}', 'missing':''}[mode]
                if mode=='missing': html=html.replace('class="room__stack"','class="wrong-carrier"')
                cases.append({'name':theme+'-'+mode,'fails':mode!='pass','html':html+'<style>'+css+'</style>'})
        runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script="""
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
(async()=>{const b=await require(cfg.pw).chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});try{
const p=await b.newPage();let out=[];for(const c of cfg.cases){await p.setContent(c.html);await p.addScriptTag({content:cfg.probe});const r=JSON.parse(await p.locator('#full-poster-render-report').textContent());out.push(r.errors.filter(e=>['ROOMS-COMPUTED-LAYOUT-014','ROOMS-BOTTOM-ALIGN-006'].includes(e.rule)))}console.log(JSON.stringify(out));
}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});
"""
        r=subprocess.run([str(runtime/'bin/node'),'-e',script],input=json.dumps({'cases':cases,'probe':probe,'pw':str(runtime/'node_modules/playwright'),'chrome':os.environ['CHROME_PATH']}),text=True,capture_output=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stderr)
        for case,errors in zip(cases,json.loads(r.stdout)):
            with self.subTest(case=case['name']):self.assertEqual(bool(errors),case['fails'],errors)

if __name__=='__main__':unittest.main()
