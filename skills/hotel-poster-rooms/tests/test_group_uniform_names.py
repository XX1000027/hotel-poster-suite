import copy,json,subprocess,unittest
from test_authorized_two_line_header import PLAN,NODE,RULES,RENDER,RUNTIME
class GroupUniformTests(unittest.TestCase):
 def test_uniform_and_mismatch(self):
  p=copy.deepcopy(PLAN);p['preflight']['rooms_header']['name_size_policy']='group-uniform'
  s=RENDER.build_probe(p,{},RULES);probe=s[s.index('>')+1:s.rindex('</script>')]
  insert='''await page.evaluate(bad=>{const rooms=document.querySelector('.rooms'),first=rooms.firstElementChild,second=first.cloneNode(true);rooms.append(second);const name=second.querySelector('.room__name');const range=document.createRange();range.selectNodeContents(name);const w=range.getBoundingClientRect().width;second.querySelector('.room__header').style.width=(80+w*30/32+.1)+'px';for(const n of rooms.querySelectorAll('.room__name'))n.style.fontSize='30px';if(bad)first.querySelector('.room__name').style.fontSize='32px';},!!t.mismatch);'''
  node=NODE.replace('await page.addScriptTag',insert+'\nawait page.addScriptTag')
  cfg={'cases':[{'id':'uniform','authorized':True},{'id':'mismatch','authorized':True,'mismatch':True}], 'probes':{'yes':probe},'playwright':str(RUNTIME/'node_modules/playwright'),'chrome':'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}
  r=subprocess.run([str(RUNTIME/'bin/node'),'-e',node],input=json.dumps(cfg),text=True,capture_output=True,timeout=60);self.assertEqual(r.returncode,0,r.stderr);res=json.loads(r.stdout);self.assertEqual(res[0]['errors'],[]);self.assertTrue(res[1]['errors'])
if __name__=='__main__':unittest.main()
