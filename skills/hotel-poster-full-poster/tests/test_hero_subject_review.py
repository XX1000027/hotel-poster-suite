import copy
import json
import pathlib
import sys
import tempfile
import unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from hero_subject_review import validate_review, file_hash, plan_hash, hero_hash, ROLES

class SubjectReview(unittest.TestCase):
    def test_all_layouts_and_stale_evidence(self):
        registry=json.loads((pathlib.Path(__file__).resolve().parents[2]/'hotel-poster-hero/assets/layout-registry.json').read_text())
        with tempfile.TemporaryDirectory() as folder:
            source=pathlib.Path(folder)/'photo';source.write_bytes(b'original viewed photo')
            html=pathlib.Path(folder)/'hero.html'
            for layout in registry['active']+registry['historical']:
                for variant in [None,*layout.get('variants',{})]:
                    with self.subTest(layout=layout['id'],variant=variant):
                        html.write_text('<style>.hero{color:white}</style><section data-html-hero-layout="'+layout['id']+'">title</section><p>package</p>')
                        p={'preflight':{'hero_html':{'layout_id':layout['id'],'variant':variant}},'modules':[]}
                        self.assertTrue(validate_review(p)) # missing-review-fail
                        r={'layout_id':layout['id'],'preflight_status':'reviewed','plan_sha256':plan_hash(p),
                           'source':{'path':str(source),'sha256':file_hash(source),'observations':'roof below title'},
                           'reference':{'path':str(source),'sha256':file_hash(source),'observations':'reference inspected'},
                           'subjects':[{'source_bbox_percent':[10,40,90,80],'protection_reason':'roof and pool'}],
                           'elements':{role:{'present':True,'subject_relation':'clear of roof','contrast':'individually readable','reference_style':'retained'} for role in ROLES},
                           'photo_fit':{'canvas':[790,930],'image_box':[0,0,790,930],'outpaint_reason':'fits'},
                           'final':{'status':'reviewed','hero_sha256':hero_hash(html),'evidence_path':str(source),'evidence_sha256':file_hash(source),'observations':'actual original size viewed'}}
                        p['hero_photo_review']=r
                        self.assertEqual([],validate_review(p,html)) # all-layouts-pass
                        changed=copy.deepcopy(p);changed['preflight']['hero_html']['variant']='changed'
                        self.assertTrue(validate_review(changed)) # changed-layout-fail
                        source.write_bytes(b'changed');self.assertTrue(validate_review(p));source.write_bytes(b'original viewed photo') # changed-image-fail
                        html.write_text(html.read_text().replace('title','changed-title'));self.assertTrue(validate_review(p,html)) # changed-render-fail
                        html.write_text(html.read_text().replace('changed-title','title').replace('package','changed-package'))
                        self.assertEqual([],validate_review(p,html))

if __name__=='__main__': unittest.main()
