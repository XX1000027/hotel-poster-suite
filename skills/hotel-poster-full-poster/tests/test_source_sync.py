import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).parents[1]/'scripts'))
from source_sync import synchronize_sources, package_source, package_price_rows


class SourceSyncTests(unittest.TestCase):
    def test_price_rows_preserve_multiple_groups_and_reference_order(self):
        facts={'package_groups':[{'id':'g','prices':[{'id':'p1','label':'1晚100元'},
                 {'id':'p2','label':'2晚180元'}], 'room_groups':[
                 {'id':'r','rooms':['A','B'],'price_refs':['p2','p1']}]}]}
        rows=package_price_rows(facts)
        self.assertEqual([r['label'] for r in rows],['2晚180元','1晚100元'])
        self.assertEqual([r['rooms'] for r in rows],[['A','B'],['A','B']])
        facts['package_groups'][0]['prices'][1]['label']='2晚199元'
        self.assertEqual(package_price_rows(facts)[0]['label'],'2晚199元')
        facts['package_groups'][0]['room_groups'][0]['price_refs']=['missing']
        with self.assertRaises(KeyError): package_price_rows(facts)

    def test_price_and_photo_changes_propagate_without_editing_snapshots(self):
        for theme in ('default', 'oriental'):
            with self.subTest(theme=theme), tempfile.TemporaryDirectory() as folder:
                root = Path(folder).resolve(); contract = root/'content.json'
                facts = {'price': '2晚889元', 'source_amendments': [{'instruction_ref':'message-2'}]}
                contract.write_text(json.dumps({'package':facts}))
                plan = {'content_contract':str(contract), 'preflight':{'poster_style':{'id':theme}},
                        'modules':[{'id':'package-main','package_route':{'source_facts_ref':'/package'}}],
                        'integrity_contract':{'numeric_fields':[{'id':'price','source_ref':'/package/price','source_extract':'amount-yuan'}],
                        'image_assignments_source':'image-package',
                        'image_assignments_external':[{'root':str(root/'logo.png'),'module':'hero'}]}}
                images = {'modules':{'rooms':{'groups':{'A':{'images':[{'path':str(root/'old.jpg')}]}}}}}
                self.assertEqual(synchronize_sources(plan, images), [])
                facts['price']='2晚999元'
                facts['source_amendments'].append({'instruction_ref':'message-3'})
                contract.write_text(json.dumps({'package':facts}))
                images['modules']['rooms']['groups']['A']['images'][0]['path']=str(root/'new.jpg')
                self.assertEqual(synchronize_sources(plan, images), [])
                self.assertEqual(plan['integrity_contract']['numeric_fields'][0]['value'], '999')
                self.assertEqual(package_source(plan,'package-main'), facts)
                self.assertEqual(plan['modules'][0]['package_route']['source_facts_v2'], facts)
                self.assertEqual(plan['integrity_contract']['image_assignments'],
                    [{'root':str(root/'new.jpg'),'module':'rooms'}, {'root':str(root/'logo.png'),'module':'hero'}])
                before=copy.deepcopy(plan)
                plan['modules'][0]['package_route']['source_facts_ref']='/absent'
                invalid=copy.deepcopy(plan)
                self.assertTrue(synchronize_sources(plan, images))
                self.assertEqual(plan, invalid)
                self.assertEqual(before['integrity_contract'],plan['integrity_contract'])

    def test_legacy_plan_unchanged(self):
        plan={'modules':[], 'integrity_contract':{'numeric_fields':[{'id':'x','value':'123'}]}}
        before=copy.deepcopy(plan)
        self.assertEqual(synchronize_sources(plan, {}), [])
        self.assertEqual(plan,before)

    def test_multiple_packages_remain_separate(self):
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/'content.json'
            file.write_text(json.dumps({'a':{'price':'100元'}, 'b':{'price':'200元'}}))
            plan={'content_contract':str(file),'modules':[
                {'id':'package-a','package_route':{'source_facts_ref':'/a'}},
                {'id':'package-b','package_route':{'source_facts_ref':'/b'}}]}
            self.assertEqual(synchronize_sources(plan,{}),[])
            self.assertEqual(package_source(plan,'package-a')['price'],'100元')
            self.assertEqual(package_source(plan,'package-b')['price'],'200元')

    def test_ambiguous_amount_is_not_guessed(self):
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/'content.json';file.write_text('{"price":"100元或200元"}')
            plan={'content_contract':str(file),'integrity_contract':{'numeric_fields':[
                {'id':'price','source_ref':'/price','source_extract':'amount-yuan','value':'old'}]}}
            before=copy.deepcopy(plan)
            self.assertTrue(synchronize_sources(plan,{}))
            self.assertEqual(plan,before)

    def test_conflicting_ownership_fails_without_mutation(self):
        plan={'integrity_contract':{'image_assignments_source':'image-package'}}
        before=copy.deepcopy(plan)
        images={'modules':{m:{'groups':{'x':{'images':[{'path':'/tmp/same.jpg'}]}}} for m in ('rooms','zone1')}}
        self.assertTrue(synchronize_sources(plan,images))
        self.assertEqual(plan,before)


if __name__=='__main__':unittest.main()
