"""OCR uses reconciled final targets; uncertain recognition must not pass."""
import contextlib, hashlib, importlib.util, io, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
SCRIPT=Path('/__HOTEL_POSTER_SUITE__/agent/skills/touring-hero/scripts/validate_hero_bitmap_ocr.py')
spec=importlib.util.spec_from_file_location('hero_review',SCRIPT)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class HeroFinalPriceReviewTests(unittest.TestCase):
    def test_final_price_and_recognition_states(self):
        for price, seen, confidence, review, code in [('648元起','648元起',.3,True,2),('648元起','648元起',.9,False,0),('889元起','889元起',.9,False,0),('889元起','648元起',.9,False,2),('648元起',None,.9,False,2)]:
            with self.subTest(price=price,seen=seen,confidence=confidence),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);image=root/'hero.png';image.write_bytes(b'isolated mock OCR input')
                plan={'preflight':{'hero_image':{'source_file':str(image),'source_sha256':hashlib.sha256(image.read_bytes()).hexdigest()}},'hero_bitmap_ocr':{'image_file':str(image),'title':'酒店','price':price}}
                p=root/'plan.json';p.write_text(json.dumps(plan));report=root/'report.json'
                observations=[] if seen is None else [{'text':'酒店','confidence':.9,'bbox':[0,.88,.5,.04]},{'text':seen,'confidence':confidence,'bbox':[0,.73,.5,.04]}]
                with patch.object(sys,'argv',[str(SCRIPT),'--plan',str(p),'--report',str(report)]),patch.object(m.subprocess,'run',return_value=subprocess.CompletedProcess([],0,json.dumps(observations),'')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(m.main(),code)
                result=json.loads(report.read_text());self.assertEqual(bool(result['review_required']),review)

    def test_scoped_user_review_in_both_themes(self):
        scenarios = ['valid', 'changed-image', 'changed-price', 'no-message',
                     'blanket', 'not-confirmed', 'wrong-text', 'wrong-position',
                     'empty-ocr', 'ocr-failed', 'other-field-wrong']
        for theme in ['default', 'oriental']:
            for scenario in scenarios:
                with self.subTest(theme=theme, scenario=scenario), tempfile.TemporaryDirectory() as tmp:
                    root=Path(tmp); image=root/'hero.png'; image.write_bytes(b'test-only bitmap')
                    digest=hashlib.sha256(image.read_bytes()).hexdigest()
                    review={'confirmed':True,'reviewer':'user','scope':'visible-text',
                            'image_sha256':digest,'text':'648元起','task_id':'test-task',
                            'message_ref':'test-task/message-2','user_quote':'已核对这张图，价格648元起正确'}
                    cfg={'image_file':str(image),'title':'酒店','price':'648元起',
                         'human_reviews':{'price':review}}
                    observations=[{'text':'酒店','confidence':.9,'bbox':[0,.88,.5,.04]},
                                  {'text':'648元起','confidence':.3,'bbox':[0,.73,.5,.04]}]
                    if scenario=='changed-image': review['image_sha256']='0'*64
                    if scenario=='changed-price': cfg['price']='889元起'; observations[1]['text']='889元起'
                    if scenario=='no-message': del review['message_ref']
                    if scenario=='blanket': review['scope']='overall-visual'
                    if scenario=='not-confirmed': review['confirmed']=False
                    if scenario=='wrong-text': observations[1]['text']='999元起'
                    if scenario=='wrong-position': observations[1]['bbox']=[0,.1,.5,.04]
                    if scenario=='empty-ocr': observations=[]
                    if scenario=='other-field-wrong': observations[0]['text']='别的酒店'
                    plan={'preflight':{'poster_style':{'id':theme},'hero_image':{'source_file':str(image),'source_sha256':digest}},'hero_bitmap_ocr':cfg}
                    p=root/'plan.json';p.write_text(json.dumps(plan)); report=root/'report.json'
                    response=subprocess.CompletedProcess([], 1 if scenario=='ocr-failed' else 0, json.dumps(observations), 'test failure')
                    with patch.object(sys,'argv',[str(SCRIPT),'--plan',str(p),'--report',str(report)]),patch.object(m.subprocess,'run',return_value=response),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                        self.assertEqual(m.main(),0 if scenario=='valid' else 2)
                    result=json.loads(report.read_text())
                    if scenario=='valid':
                        self.assertEqual(result['manual_matches']['price']['method'],'user-confirmed-low-confidence')
                        self.assertEqual(result['minimum_confidence']['price'],.5)

if __name__=='__main__':unittest.main()
