import copy,json,unittest
from pathlib import Path
from zone1_mapping_audit import audit_mapping

class MappingAuditTests(unittest.TestCase):
 def setUp(self):
  f=json.loads((Path(__file__).parent/'fixtures/sanchunli-mapping.json').read_text())
  self.c=f['content'];self.i=f['images'];z=self.c['zone1'];z['mapping_review']={'stores':{}}
  subjects=['木楼与餐厅','建筑绿植、SPA和泳池','入口与公共空间','观景与日间苗寨','夜景与暮色']
  for s,subject in zip(z['sections'],subjects):
   s['image_review']={'image_paths':[x['path'] for x in self.i['modules']['zone1']['groups'][s['source_group']]['images']], 'subject_summary':subject}
   s['source_mapping_reason']='用户确认的原文片段对应'+subject
  for store in ['meng','zhong']:
   rows=[s for s in z['sections'] if s['store_id']==store]
   z['mapping_review']['stores'][store]={'source_text':''.join(s['body'] for s in rows),'source_location':'贵州·黔东南苗族侗族自治州.pdf，用户确认分段回归基准','semantic_units':[{'text':s['body'],'section_id':s['id'],'reason':s['source_mapping_reason']} for s in rows]}
 def codes(self):return {x['code'] for x in audit_mapping(self.c,self.i)['issues']}
 def test_confirmed_two_and_three_sections(self):
  self.assertEqual(self.codes(),set())
  self.assertEqual([sum(s['store_id']==k for s in self.c['zone1']['sections']) for k in ['meng','zhong']],[2,3])
 def test_all_in_s1_is_detected(self):
  rows=self.c['zone1']['sections'];rows[0]['body']+=rows[1]['body'];rows[1]['body']=''
  self.assertIn('ALL-IN-S1',self.codes());self.assertIn('UNIT-MAPPING',self.codes())
 def test_duplicate_copy(self):
  self.c['zone1']['sections'][0]['body']*=2
  self.assertIn('COPY-COVERAGE',self.codes())
 def test_omitted_copy(self):
  self.c['zone1']['sections'][-1]['body']=''
  self.assertIn('COPY-COVERAGE',self.codes())
 def test_unviewed_group(self):
  self.c['zone1']['sections'][0]['image_review']['image_paths']=[]
  self.assertIn('PHOTO-REVIEW',self.codes())
 def test_reason_without_subject_is_insufficient(self):
  self.c['zone1']['sections'][0]['image_review']['subject_summary']=''
  self.assertIn('MAPPING-REASON',self.codes())
 def test_legitimate_unsplit_narrative(self):
  z=self.c['zone1'];z['sections']=z['sections'][:2];groups={s['source_group'] for s in z['sections']};self.i['modules']['zone1']['groups']={k:v for k,v in self.i['modules']['zone1']['groups'].items() if k in groups}
  z['sections'][0]['body']='民宿坐落山间。';z['sections'][1]['body']='';z['sections'][1]['image_review']['no_copy_reason']='补充设施照片，来源无独立设施描述'
  z['mapping_review']['stores']={'meng':{'source_text':'民宿坐落山间。','source_location':'合成单叙事回归案例','semantic_units':[{'text':'民宿坐落山间。','section_id':'meng-s1','reason':'唯一叙事对应山间建筑'}],'all_in_s1_review':{'compared_groups':list(groups),'reason':'已比较两组，唯一原句描述位置，不拆分短句给设施组'}}}
  self.assertEqual(self.codes(),set())
 def test_consistency_is_not_semantic_pass(self):
  self.assertEqual(audit_mapping(self.c,self.i)['semantic_status'],'human-review-required')
if __name__=='__main__':unittest.main()
