"""Browser regressions for source-bound user-authorized two-line room headers."""
import copy,json,subprocess,unittest
from test_room_name_fit import RENDER,SKILLS,RUNTIME
RULES=[dict(r,skill='hotel-poster-rooms') for r in json.loads((SKILLS/'hotel-poster-rooms/references/gate-contract.json').read_text())['rules'] if r['id'] in ['ROOMS-NAME-FIT-015','ROOMS-COMPUTED-LAYOUT-014']]
QUOTE='User explicitly requests two-line room headers'
CONTENT={'user_revisions':[{'source':'user-current-turn','scope':'rooms.header','quote':QUOTE}]}
PLAN={'preflight':{'rooms_header':{'layout':'two-line','source':'user-current-turn','user_quote':QUOTE}},'_content_contract':CONTENT,'modules':[{'id':'rooms-test','allowed_css_overrides':[{'selector':'.room__header','property':p,'source':'user-current-turn','reason':QUOTE} for p in ['flex-direction','align-items','gap']]}]}
NODE=r'''
const fs=require('fs'),cfg=JSON.parse(fs.readFileSync(0,'utf8'));const{chromium}=require(cfg.playwright);
(async()=>{const browser=await chromium.launch({headless:true,executablePath:cfg.chrome});const page=await browser.newPage();let results=[];try{for(const t of cfg.cases){
await page.setContent(`<style>*{box-sizing:border-box;margin:0;padding:0}.poster,.rooms{width:790px}.rooms{display:flex;flex-direction:column;gap:60px}.room{display:flex;flex-direction:column;gap:20px}.room__header{display:flex;flex-direction:column;align-items:flex-start;justify-content:space-between;gap:${t.badgap?4:12}px;padding:0 40px}.room__name{font:500 ${t.shrink?26:32}px/1.2 Arial;white-space:nowrap}.room__meta{font:400 ${t.smallmeta?20:22}px/1.2 Arial;white-space:nowrap}.room__photos{width:790px;padding:0 40px;display:flex;flex-direction:column;gap:12px}.room__main{width:710px;height:400px}</style><main class="poster"><div class="rooms"><article class="room" data-room-layout="single"><header class="room__header" data-user-authorized="true"><h3 class="room__name">${t.overflow?'Seaview '.repeat(30):'Seaview Room'}</h3><p class="room__meta">1.8m bed | 55m²</p></header><div class="room__photos"><div class="room__main"></div></div></article></div></main>`);
await page.addScriptTag({content:cfg.probes[t.authorized?'yes':'no']});const report=JSON.parse(await page.locator('#full-poster-render-report').textContent());results.push({id:t.id,errors:report.errors.filter(e=>['ROOMS-NAME-FIT-015','ROOMS-COMPUTED-LAYOUT-014'].includes(e.rule))});}
console.log(JSON.stringify(results));}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
'''
class AuthorizedTwoLineTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  def probe(plan):
   s=RENDER.build_probe(plan,{},RULES);return s[s.index('>')+1:s.rindex('</script>')]
  cases=[dict(id='authorized',authorized=True),dict(id='unauthorized',authorized=False),dict(id='overflow',authorized=True,overflow=True),dict(id='badgap',authorized=True,badgap=True),dict(id='smallmeta',authorized=True,smallmeta=True),dict(id='shrink',authorized=True,shrink=True)]
  cfg=dict(cases=cases,probes={'yes':probe(PLAN),'no':probe({})},playwright=str(RUNTIME/'node_modules/playwright'),chrome='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
  result=subprocess.run([str(RUNTIME/'bin/node'),'-e',NODE],input=json.dumps(cfg),text=True,capture_output=True,timeout=60)
  if result.returncode:raise RuntimeError(result.stderr)
  cls.results={r['id']:r['errors'] for r in json.loads(result.stdout)}
 def test_authorized_two_line_pass(self):self.assertEqual(self.results['authorized'],[])
 def test_unapproved_two_line_fail(self):self.assertTrue(self.results['unauthorized'])
 def test_authorized_two_line_bad_geometry_fail(self):
  for k in ['overflow','badgap','smallmeta','shrink']:
   with self.subTest(k=k):self.assertTrue(self.results[k])
 def test_missing_or_mismatched_evidence_cannot_authorize(self):
  self.assertTrue(RENDER.user_authorized_two_line_rooms(PLAN,CONTENT))
  self.assertFalse(RENDER.user_authorized_two_line_rooms(PLAN,{}))
  p=copy.deepcopy(PLAN);p['modules'][0]['allowed_css_overrides'].pop();self.assertFalse(RENDER.user_authorized_two_line_rooms(p,CONTENT))
  p=copy.deepcopy(PLAN);p['preflight']['rooms_header']['user_quote']='different';self.assertFalse(RENDER.user_authorized_two_line_rooms(p,CONTENT))
if __name__=='__main__':unittest.main()
