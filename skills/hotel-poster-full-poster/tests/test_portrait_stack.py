"""Real shared assets under browser-computed geometry checks."""
import json, os, re, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from poster_render_validator import build_probe
A=ROOT.parent/'hotel-poster-public-area/assets'
CASES=['portrait-stack-pass','portrait-stack-gap-fail','portrait-stack-orientation-fail','top-portrait-stack-pass','top-portrait-stack-height-fail','portrait-stack-label-overflow-fail']
def main():
    contract=json.loads((ROOT/'references/full-poster-contract.json').read_text())
    probe=build_probe({'preflight':{'module_titles':{}}},contract,[])
    probe=probe[probe.index('>')+1:probe.rindex('</script>')]
    cases=[]
    for name in CASES:
        path=A/('shared-top-landscape-portrait-stack.html' if name.startswith('top-') else 'shared-portrait-stack-1p2l.html')
        html=path.read_text().replace('<head>','<head><base href="'+A.as_uri()+'/">')
        extra=''
        if name=='portrait-stack-gap-fail':extra='.pa-portrait-stack{gap:12px}'
        if name=='portrait-stack-orientation-fail':html=html.replace('data-photo-role="portrait"','data-photo-role="landscape"',1)
        if name=='top-portrait-stack-height-fail':extra='.pa-top-portrait-stack__top{height:380px}'
        if name=='portrait-stack-label-overflow-fail':extra='.pa-portrait-stack__label-line{font-size:150px}'
        html=html.replace('</head>','<style>'+extra+'</style></head>')
        cases.append({'name':name,'html':html,'pass':name.endswith('-pass')})
    # Both consuming wrappers must preserve the same shared atom.
    for wrapper in ['zone2-portrait-stack-1p2l','zone2-top-landscape-portrait-stack']:
        path=ROOT.parent/'hotel-poster-zone2-facilities/assets'/(wrapper+'.html')
        cases.append({'name':wrapper+'-pass','html':path.read_text().replace('<head>','<head><base href="'+path.parent.as_uri()+'/">'),'pass':True})
    runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
    js=r"""
const fs=require('fs'),cfg=JSON.parse(fs.readFileSync(0,'utf8'));const {chromium}=require(cfg.playwright);
(async()=>{const b=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox','--allow-file-access-from-files']});try{const p=await b.newPage({viewport:{width:790,height:1100}}),results=[];
for(const c of cfg.cases){await p.goto('file:///tmp/');await p.setContent(c.html);await p.evaluate(()=>document.fonts.ready);await p.addScriptTag({content:cfg.probe});const report=JSON.parse(await p.locator('#full-poster-render-report').textContent());const errors=report.errors.filter(e=>e.rule==='FP-PUBLIC-PORTRAIT-STACK-034');results.push({name:c.name,expected:c.pass,passed:!errors.length,errors});if(c.name==='portrait-stack-pass'||c.name==='top-portrait-stack-pass'){const locator=p.locator(c.name.startsWith('top-')?'.pa-top-portrait-stack':'.pa-portrait-stack').first();await locator.screenshot({path:'/tmp/'+c.name+'.png'});}}
console.log(JSON.stringify(results));}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});
"""
    result=subprocess.run([str(runtime/'bin/node'),'-e',js],input=json.dumps({'playwright':str(runtime/'node_modules/playwright'),'chrome':os.environ.get('CHROME_PATH','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),'probe':probe,'cases':cases}),text=True,capture_output=True,timeout=60)
    if result.returncode:print(result.stderr);return 2
    results=json.loads(result.stdout)
    Path('/tmp/portrait-stack-regression.json').write_text(json.dumps(results,indent=2))
    failures=[x for x in results if x['expected']!=x['passed']]
    if failures:print(json.dumps(failures,indent=2));return 2
    print('[PASS] '+str(len(results))+' shared-asset and wrapper browser cases');return 0
if __name__=='__main__':sys.exit(main())
