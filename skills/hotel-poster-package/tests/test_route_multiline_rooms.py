import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / 'scripts' / 'validate_package_route_v2.py'
spec = importlib.util.spec_from_file_location('package_route', path)
route = importlib.util.module_from_spec(spec)
spec.loader.exec_module(route)


class MultilineRooms(unittest.TestCase):
    def test_room_lines_and_inherited_benefits(self):
        pdf = ('套餐sku 01\n价格：1晚 499元起、2晚799元起\n房型: 高级双床房\n高级大床房\n权益：早餐\n'
               '套餐sku 02\n价格：1晚599元起\n房型: 亲子家庭房\n权益同上\n使用政策')
        facts = {'package_groups': [
            {'id': 'g1', 'prices': [{'id': 'p1', 'label': '1晚499元'}, {'id': 'p2', 'label': '2晚799元'}],
             'room_groups': [{'id': 'r1', 'rooms': ['高级双床房', '高级大床房'], 'price_refs': ['p1', 'p2']}]},
            {'id': 'g2', 'prices': [{'id': 'p3', 'label': '1晚599元'}],
             'room_groups': [{'id': 'r2', 'rooms': ['亲子家庭房'], 'price_refs': ['p3']}]},
        ]}
        errors, result = route.validate_price_room_ownership(facts, pdf)
        self.assertEqual(errors, [])
        self.assertEqual(result['verified_relationships'], 5)
        facts['package_groups'][0]['room_groups'][0]['rooms'].pop()
        self.assertTrue(route.validate_price_room_ownership(facts, pdf)[0])

    def test_benefit_text_across_inline_markup(self):
        facts = {'benefits': {'bindings': [{'id': 'x', 'scope': 'per_price', 'price_refs': ['p2'],
                  'items': [{'label': '鱼头煲/温泉票(二选一)'}]}]}}
        html = '<div data-benefit-binding-id="x" data-price-refs="p2">鱼头煲/温泉票<span>(二选一)</span></div>'
        self.assertEqual(route.validate_html_benefit_bindings(facts, html)[0], [])
        self.assertTrue(route.validate_html_benefit_bindings(facts, html.replace('温泉票', '早餐'))[0])

    def test_benefit_must_stay_in_its_own_carrier(self):
        facts = {'benefits': {'bindings': [{'id': 'x', 'scope': 'per_price', 'price_refs': ['p2'],
                  'items': [{'label': '温泉门票'}]}]}}
        start = '<div data-benefit-binding-id="x" data-price-refs="p2">'
        cases = {
            'later sibling': start + '早餐</div><div>温泉门票</div>',
            'nested other price': start + '<div data-benefit-binding-id="y" data-price-refs="p1">温泉门票</div></div>',
            'duplicate id': start + '温泉门票</div>' + start + '温泉门票</div>',
            'wrong price': start.replace('p2', 'p1') + '温泉门票</div>',
            'hidden': start + '<span hidden>温泉门票</span></div>',
            'inline hidden': start + '<span style="display:none">温泉门票</span></div>',
            'script': start + '<script>温泉门票</script></div>',
            'comment': start + '<!-- 温泉门票 --></div>',
            'unclosed': start + '温泉门票',
        }
        for name, html in cases.items():
            with self.subTest(name=name):
                self.assertTrue(route.validate_html_benefit_bindings(facts, html)[0])

    def test_long_carrier_and_entities(self):
        facts = {'benefits': {'bindings': [{'id': 'x', 'scope': 'per_price', 'price_refs': ['p2'],
                  'items': [{'label': '温泉门票(二选一)'}]}]}}
        html = '<div data-benefit-binding-id="x" data-price-refs="p2">' + '<span></span>' * 600
        html += '温泉门票<br><span>&#40;二选一&#41;</span></div><div>其他内容</div>'
        self.assertEqual(route.validate_html_benefit_bindings(facts, html)[0], [])

    def test_wrapped_room_name_remains_one_room(self):
        facts = {'package_groups': [{'id': 'g', 'prices': [{'id': 'p', 'label': '1晚499元'}],
                  'room_groups': [{'id': 'r', 'rooms': ['豪华湖景大床房'], 'price_refs': ['p']}]}]}
        pdf = '套餐sku 01\n价格：1晚499元\n房型：豪华湖景\n大床房\n权益同上\n使用政策'
        errors, result = route.validate_price_room_ownership(facts, pdf)
        self.assertEqual(errors, [])
        self.assertEqual(result['verified_relationships'], 1)


if __name__ == '__main__':
    unittest.main()
