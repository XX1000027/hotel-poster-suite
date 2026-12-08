import sys,json,copy,unittest
from pathlib import Path
sys.path.insert(0,'/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts')
from prepare_package_revision import prepare
from verify_pdf_content import plan_evidence_errors
P=Path('/__HOTEL_POSTER_SUITE__/home/Downloads/阿若康巴-full-poster/asset-plan.json')
class RevisionTests(unittest.TestCase):
 def test_l_to_a_and_preferences(self):
  a=json.loads(P.read_text());m=next(m for m in a['modules'] if m['id']=='package-family');m['package_family']['layout']='L';a['design_preferences']={'room_max_px':28,'card_bottom_px':34};out=prepare(a);n=next(m for m in out['modules'] if m['id']=='package-family');self.assertEqual(n['package_family']['layout'],'A');self.assertNotIn('selected_layout',n['package_route']);self.assertNotIn('frozen_css',n);self.assertEqual(out['design_preferences'],a['design_preferences']);self.assertTrue(out['package_revision']['requires_family_rebuild'])
 def test_amount_only_preserves_layout(self):
  a=json.loads(P.read_text());out=prepare(a);self.assertFalse(out['package_revision']['requires_family_rebuild'])
 def test_missing_pdf_scope(self):
  a=json.loads(P.read_text());a.pop('existing_project_revision',None);self.assertTrue(plan_evidence_errors(a));a['existing_project_revision']={'mode':'effective-contract-edit','source':'user-current-turn','quote':'你直接修改html不行吗'};self.assertEqual(plan_evidence_errors(a),[]);self.assertEqual(a['source_review']['status'],'needs-review');a['pdf_content_evidence']['report_sha256']='invalid';self.assertTrue(plan_evidence_errors(a))
if __name__=='__main__':unittest.main()
