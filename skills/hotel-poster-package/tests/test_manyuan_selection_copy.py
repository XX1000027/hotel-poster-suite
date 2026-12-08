import copy
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
from package_route_model import derive_candidates_v2, rank_candidates_v2, selected_layout_v2, candidate_assessment_v2
from package_copy_checks import normalize_business_text, package_copy_errors


def facts():
    groups = []
    for i, (rooms, labels) in enumerate([
        (['橙如愿|悠然疗愈大床房'], ['3晚597元起']),
        (['逢知己丨松弛零压双床房','有好柿丨欢喜深睡大床房','共此时丨躺平舒适亲子房','莓烦恼丨沐氧柔酪大床房'], ['1晚388元起','2晚688元起','3晚888元起'])]):
        prices = [{'id':f'p{i}-{j}', 'label':x} for j,x in enumerate(labels)]
        groups.append({'id':f'g{i}', 'title':'/'.join(rooms), 'presentation':'explicit_room_groups','prices':prices,'room_groups':[{'id':f'r{i}','rooms':rooms,'price_refs':[p['id'] for p in prices]}]})
    return {'version':2,'package_groups':groups,'benefits':{'scope':'shared_all'},'rules':{'scope':'shared_all'},'grouping':{'dimension':'none'}}


class Regression(unittest.TestCase):
    def test_unnamed_groups_allow_f_without_rewriting_source(self):
        f=facts(); before=copy.deepcopy(f)
        self.assertIn('F',derive_candidates_v2(f)); self.assertEqual(rank_candidates_v2(f)[0],'A')
        self.assertEqual(selected_layout_v2(f,{'selected_layout':'F','source':'user-current-turn','quote':'改成f','reason':'保留确认样式'}),('F',[]))
        self.assertEqual(f,before)
        self.assertTrue(any('容量复核' in x['reason'] for x in candidate_assessment_v2(f) if x['layout']=='D'))
    def test_no_blanket_override(self):
        self.assertTrue(selected_layout_v2(facts(),{'selected_layout':'K','source':'user-current-turn','quote':'用K','reason':'test'})[1])
    def test_private_benefits_do_not_gain_f(self):
        f=facts(); f['benefits']['scope']='per_package_group'; self.assertNotIn('F',derive_candidates_v2(f))
    def test_parens(self):
        self.assertEqual(normalize_business_text('茶体验（茶饼可带走）【享】'),'茶体验(茶饼可带走)【享】')
        self.assertTrue(package_copy_errors('<div data-package-role="benefits">茶体验&#65288;茶饼可带走&#65289;</div>'))
        self.assertFalse(package_copy_errors('<div class="hero">（亮点）</div><div data-package-role="benefits">茶体验(茶饼可带走)<script>（代码）</script></div>'))

if __name__ == '__main__': unittest.main()
