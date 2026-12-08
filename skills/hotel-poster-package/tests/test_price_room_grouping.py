import copy
import unittest
from test_package_route_v2 import validator


SOURCE = '''套餐sku 01
价格：2晚899元起
房型：高级大床房/高级双床房
套餐sku 02
价格：2晚1039元起
房型：藏式大床房/豪华大床房
套餐sku 03
价格：1晚658元起
房型：藏式双床房/高级家庭房
套餐sku 04 (副本)
共同权益or单店权益
早餐
使用政策
有效期内使用
'''


def facts():
    return {'package_groups': [{
        'id': 'main', 'title': '三档房型套餐',
        'prices': [{'id': 'p1', 'label': '2晚899元'},
                   {'id': 'p2', 'label': '2晚1039元'},
                   {'id': 'p3', 'label': '1晚658元'}],
        'room_groups': [
            {'id': 'r1', 'rooms': ['高级大床房', '高级双床房'], 'price_refs': ['p1']},
            {'id': 'r2', 'rooms': ['藏式大床房', '豪华大床房'], 'price_refs': ['p2']},
            {'id': 'r3', 'rooms': ['藏式双床房', '高级家庭房'], 'price_refs': ['p3']},
        ]}]}


class PriceRoomGroupingTests(unittest.TestCase):
    def test_three_skus_in_one_group_and_empty_copy(self):
        errors, report = validator.validate_price_room_ownership(facts(), SOURCE)
        self.assertEqual(errors, [])
        self.assertEqual(report['valid_pdf_skus'], 3)
        self.assertEqual(report['ignored_empty_pdf_skus'], 1)
        self.assertEqual(report['matched_package_groups'], 1)
        self.assertEqual(report['verified_relationships'], 6)

    def test_three_separate_groups_equally_valid(self):
        data = facts(); group = data['package_groups'][0]
        data['package_groups'] = [dict(id=str(i), prices=[price], room_groups=[room])
                                  for i, (price, room) in enumerate(zip(group['prices'], group['room_groups']))]
        self.assertEqual(validator.validate_price_room_ownership(data, SOURCE)[0], [])

    def test_swapped_price_refs_fail_even_when_all_values_exist(self):
        data = facts(); rooms = data['package_groups'][0]['room_groups']
        rooms[0]['price_refs'], rooms[1]['price_refs'] = rooms[1]['price_refs'], rooms[0]['price_refs']
        self.assertTrue(validator.validate_price_room_ownership(data, SOURCE)[0])

    def test_missing_extra_duplicate_and_unbound_fail(self):
        for mutation in ('missing', 'extra', 'duplicate', 'unbound', 'unknown_ref'):
            with self.subTest(mutation=mutation):
                data = facts(); group = data['package_groups'][0]
                if mutation == 'missing':
                    group['room_groups'].pop(); group['prices'].pop()
                elif mutation == 'extra':
                    group['room_groups'][0]['rooms'].append('未知房型')
                elif mutation == 'duplicate':
                    data['package_groups'].append(copy.deepcopy(group))
                elif mutation == 'unbound':
                    group['prices'].append({'id': 'unused', 'label': '1晚199元'})
                else:
                    group['room_groups'][0]['price_refs'] = ['missing']
                self.assertTrue(validator.validate_price_room_ownership(data, SOURCE)[0])

    def test_nonempty_incomplete_sku_not_ignored(self):
        source = SOURCE.replace('套餐sku 04 (副本)', '套餐sku 04 (副本)\n价格：1晚199元')
        self.assertTrue(validator.validate_price_room_ownership(facts(), source)[0])

    def test_pdf_line_wrap_does_not_split_room_name(self):
        source = SOURCE.replace('高级大床房/', '高级大\n床房/')
        self.assertEqual(validator.validate_price_room_ownership(facts(), source)[0], [])

    def test_benefit_price_is_not_a_package_price(self):
        source = SOURCE.replace('套餐sku 02', '权益：赠送标价1晚199元体验\n套餐sku 02')
        self.assertEqual(validator.validate_price_room_ownership(facts(), source)[0], [])

    def test_no_skus_fails(self):
        self.assertTrue(validator.validate_price_room_ownership(facts(), '')[0])


if __name__ == '__main__':
    unittest.main()
