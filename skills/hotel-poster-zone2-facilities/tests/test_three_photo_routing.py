import importlib.util,pathlib,sys,unittest
HARNESS=pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / 'skills/hotel-poster-full-poster/scripts/poster_asset_harness.py'
sys.path.insert(0,str(HARNESS.parent));spec=importlib.util.spec_from_file_location('poster_asset_harness',HARNESS);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
REGRESSION_CASES=['zone2-vertical-default-pass','zone2-horizontal-unjustified-fail','zone2-horizontal-user-pass','zone2-primary-missing-fail','zone2-three-photo-3a-crop-fail']
def decision(selected='3-C',primary=True):
 return {'layout_decisions':[{'section_id':'z2-1','image_signature':{'landscape':3,'portrait':0},'eligible_layouts':['3-A','3-B','3-C'],'selected':selected,'primary_image':'/images/大.jpg' if primary else '', 'source_images':[{'path':'/images/'+n,'width':6000,'height':4000} for n in (['大.jpg','a.jpg','b.jpg'] if primary else ['c.jpg','a.jpg','b.jpg'])],'candidate_assessment':{k:{'status':'selected' if k==selected else 'rejected','reason':'specific content comparison','horizontal_crop_by_image':[.2,.2,.2]} for k in ['3-A','3-B','3-C']}}]}
class RouteTests(unittest.TestCase):
 def test_vertical_default(self):self.assertEqual(module.validate_zone2_layout_decisions(decision()),[])
 def test_horizontal_needs_reason(self):self.assertTrue(any('vertical-first' in e for e in module.validate_zone2_layout_decisions(decision('3-B'))))
 def test_user_horizontal(self):
  d=decision('3-B');d['layout_decisions'][0]['selection_override']={'source':'user-current-turn','quote':'用左右排列','reason':'user selected'};self.assertEqual(module.validate_zone2_layout_decisions(d),[])
 def test_specific_content_exception(self):
  d=decision('3-B');row=d['layout_decisions'][0];row['vertical_layout_conflict']={'preferred_layout':'3-C','kind':'subject-obscured','image_path':'/images/a.jpg','reason':'bottom pair crops required subject','alternative_preserves_content':'left-right frame retains subject'};self.assertEqual(module.validate_zone2_layout_decisions(d),[])
  row['vertical_layout_conflict']['image_path']='/unrelated.jpg';self.assertTrue(module.validate_zone2_layout_decisions(d))
 def test_primary_binding(self):
  d=decision();d['layout_decisions'][0]['primary_image']='';self.assertTrue(any('primary_image' in e for e in module.validate_zone2_layout_decisions(d)))
 def test_two_landscapes(self):
  d={'layout_decisions':[{'image_signature':{'landscape':2,'portrait':0},'eligible_layouts':['double-stack','2H'],'selected':'double-stack'}]};self.assertEqual(module.validate_zone2_layout_decisions(d),[])
  d['layout_decisions'][0]['selected']='2H';self.assertTrue(module.validate_zone2_layout_decisions(d))
  d['layout_decisions'][0]['selection_override']={'source':'user-current-turn','quote':'两张左右排','reason':'explicit'};self.assertEqual(module.validate_zone2_layout_decisions(d),[])
 def test_three_a_crop_limit(self):
  d=decision('3-A',False);row=d['layout_decisions'][0];row['selection_override']={'source':'user-current-turn','quote':'三张并排','reason':'explicit'};self.assertEqual(module.validate_zone2_layout_decisions(d),[])
  row['candidate_assessment']['3-A']['horizontal_crop_by_image']=[.4,.2,.2];self.assertTrue(any('horizontal crop' in e for e in module.validate_zone2_layout_decisions(d)))
 def test_mixed_unchanged(self):
  d={'layout_decisions':[{'image_signature':{'landscape':1,'portrait':1},'eligible_layouts':['style5'],'selected':'style5'}]};self.assertEqual(module.validate_zone2_layout_decisions(d),[])
if __name__=='__main__':unittest.main()
