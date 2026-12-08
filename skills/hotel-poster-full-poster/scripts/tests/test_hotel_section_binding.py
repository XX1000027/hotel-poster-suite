import unittest, copy
from hotel_section_binding import bind_sections,render_opener,OPENER_LAYOUT_CSS
class BindingTests(unittest.TestCase):
 def setUp(self):
  self.c={'stores':[{'id':x} for x in ['a','b','c']], 'zone1':{'sections':[]}}
  self.m={'zone1_sections':[]};self.i={'modules':{'zone1':{'groups':{}}}};self.a=[]
  for store in ['a','b','c']:
   for j,quote in enumerate(['酒店面向古城。','庭院安静。'],1):
    sid=f'{store}-{j}'
    self.c['zone1']['sections'].append({'id':sid,'body':quote,'source_group':sid,'section_binding':{'store_id':store,'reason':'连续原文两个语义单元，s1/s2照片辅助确认','source_quote':quote,'source_pdf':'source.pdf','source_pages':[1,2]}})
    self.m['zone1_sections'].append({'section_id':sid,'exchange_group':store,'module_id':sid})
    self.i['modules']['zone1']['groups'][sid]={'images':[{'orientation':'landscape'}]*2}
    self.a.append({'id':sid,'asset':'zone1-oriental-s1-double-landscape.html' if j==1 else 'other.html'})
 def run_binding(self):return bind_sections(self.c,self.m,self.i,self.a,True)
 def test_each_store_s1(self):
  r=self.run_binding();self.assertEqual([[x['is_s1'] for x in v] for v in r.values()],[[True,False]]*3)
 def test_later_store_wrong_asset(self):
  self.a[2]['asset']='other.html'
  with self.assertRaisesRegex(ValueError,'b/b-1'):self.run_binding()
 def test_unbound_copy(self):
  self.m['zone1_sections'].pop()
  with self.assertRaisesRegex(ValueError,'exactly once'):self.run_binding()
 def test_wrong_store(self):
  self.c['zone1']['sections'][2]['section_binding']['store_id']='a'
  with self.assertRaisesRegex(ValueError,'semantic/store'):self.run_binding()
 def test_no_hard_split_to_match_folders(self):
  self.c['zone1']['sections'][0]['body']='酒店面向古城。庭院安静。'
  with self.assertRaisesRegex(ValueError,'source quote'):self.run_binding()
 def test_two_line_css_scope(self):
  self.assertIn('data-opener-title-mode="semantic-two-line"',OPENER_LAYOUT_CSS)
  self.assertIn("line-height:1.2",OPENER_LAYOUT_CSS)
  self.assertNotIn("span",OPENER_LAYOUT_CSS)
 def test_brackets(self):
  self.assertIn('data-oriental-title',render_opener('丽江庭院',oriental=True))
  for name in ['丽江庭院(古城店)','丽江庭院（古城店）']:
   self.assertNotIn('data-oriental-title',render_opener(name,oriental=True))
  self.assertNotIn('data-oriental-title',render_opener('丽江庭院',oriental=False))
 def test_canonical_break(self):
  out=render_opener('品牌·度假庭院',lines=['品牌·','度假庭院'],oriental=True)
  self.assertEqual(out.count('<br>'),1);self.assertNotIn('<span',out)
  with self.assertRaises(ValueError):render_opener('完整酒店名',lines=['酒店名'])
if __name__=='__main__':unittest.main()
