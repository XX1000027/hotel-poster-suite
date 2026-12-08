import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from prepare_single_room_inventory import prepare
class SingleRoomInventory(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();p=Path(self.tmp.name);self.paths=[]
  for i in range(3):
   f=p/f'{i}.png';f.write_bytes(b'fixture image bytes');self.paths.append(str(f))
  self.package={'modules':{'rooms':{'groups':{'room':{'images':[{'path':x,'orientation':'landscape'} for x in self.paths]}}}}};self.choices={'room':{'selected':self.paths[1],'reviewed':True,'reason':'床区完整'}}
 def tearDown(self):self.tmp.cleanup()
 def test_selected_and_excluded_are_consistent(self):
  out=prepare(self.package,self.choices);g=out['modules']['rooms']['groups']['room'];self.assertEqual(g['image_count'],1);self.assertEqual(g['images'][0]['path'],self.paths[1]);self.assertEqual(len(g['excluded_images']),2);self.assertEqual(out['image_usage_policy']['required_image_paths'],[self.paths[1]]);self.assertEqual(len(self.package['modules']['rooms']['groups']['room']['images']),3)
 def test_missing_room_choice_rejected(self):
  with self.assertRaises(ValueError):prepare(self.package,{})
 def test_no_automatic_first_photo_fallback(self):
  self.choices['room'].pop('selected')
  with self.assertRaises(ValueError):prepare(self.package,self.choices)
 def test_unreviewed_choice_rejected(self):
  self.choices['room']['reviewed']=False
  with self.assertRaises(ValueError):prepare(self.package,self.choices)
 def test_foreign_photo_rejected(self):
  self.choices['room']['selected']='/not-in-candidates.png'
  with self.assertRaises(ValueError):prepare(self.package,self.choices)
 def test_idempotent_selection_preserves_exclusions(self):
  out=prepare(self.package,self.choices);self.assertEqual(prepare(out,self.choices),out)
 def test_previous_stack_metadata_is_replaced(self):
  self.package['modules']['rooms']['groups']['room'].update(required_image_count=2,expected_layout='stack')
  g=prepare(self.package,self.choices)['modules']['rooms']['groups']['room']
  self.assertEqual(g['required_image_count'],1);self.assertEqual(g['expected_layout'],'single')
if __name__=='__main__':unittest.main()
