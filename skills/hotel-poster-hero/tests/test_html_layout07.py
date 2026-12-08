from unittest.mock import patch
import sys,unittest,json,subprocess
from pathlib import Path
H=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(H.parent/'hotel-poster-full-poster/scripts'))
import poster_asset_harness as harness
class Layout07Tests(unittest.TestCase):
 @patch('hero_subject_review.validate_review', side_effect=lambda *args, **kwargs: [])
 def test_title_routes(self, _review):
  for title,valid in [('行山世外',True),('山林溪居',True),('三字名',False),('',False)]:
   plan={'modules':[{'asset':str(H/'assets/layout-07/hero-layout-07.html')}],'preflight':{'hero_html':{'layout_id':'html-hero-07','mode':'html-photo','visible_title':title}}}
   self.assertEqual(not harness.validate_html_hero_selection(plan),valid)
 def test_badge_modes(self):
  js=(H/'assets/layout-07/hero-layout-07.js').read_text().split('async function alignExchangeBadge')[0]
  fixture="const vm=require('vm'),assert=require('assert');const source="+json.dumps(js)+";for(const mode of ['single','exchange',undefined]){let removed=false;const root={dataset:{offerMode:mode},querySelector:()=>({remove(){removed=true}})};vm.runInNewContext(source,{document:{querySelector:()=>root,getElementById:()=>null}});assert.equal(removed,mode!=='exchange')}"
  subprocess.run(['node','-e',fixture],check=True)
if __name__=='__main__':unittest.main()
