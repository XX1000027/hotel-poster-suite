import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from render_revision import freeze_render_revision, render_order_errors


class RenderRevisionTests(unittest.TestCase):
    def test_metadata_and_real_changes_in_both_themes(self):
        for theme in ('default', 'oriental'):
            with self.subTest(theme=theme), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                content = {'rooms': [{'name': '房型', 'meta': '床｜35m²'}],
                           'price': '889', 'source': '/old.pdf'}
                cp = root / 'content.json'
                cp.write_text(json.dumps(content))
                photo = root / 'image.jpg'; photo.write_bytes(b'first')
                inventory = {'modules': {'rooms': {'groups': {'one': {'images': [{'path': str(photo)}]}}}}}
                ip = root / 'images.json'; ip.write_text(json.dumps(inventory))
                plan = {'content_contract': str(cp), 'image_package': str(ip),
                        'preflight': {'poster_style': {'id': theme}},
                        'modules': [{'asset_sha256': 'asset', 'allowed_css_overrides': []}],
                        'frozen_at_ns': 100, 'integrity_contract': {'content_provenance': {'rooms': 'wireframe-pdf'}}}
                freeze_render_revision(plan, 100)
                self.assertTrue(render_order_errors(plan, 99))
                self.assertEqual(render_order_errors(plan, 150), [])
                content.update(source='/moved.pdf', user_updates='/new-log.json', user_revision={'changes': ['clarified']})
                cp.write_text(json.dumps(content))
                plan['integrity_contract']['content_provenance']['rooms'] = 'user-confirmed'
                plan.update(frozen_at_ns=200, content_contract_sha256='new', preflight_result={'validated_at_ns': 200})
                freeze_render_revision(plan, 200)
                self.assertEqual(plan['render_revision']['required_after_ns'], 100)
                self.assertEqual(render_order_errors(plan, 150), [])
                baseline = copy.deepcopy(plan)
                reviewed = copy.deepcopy(plan)
                reviewed['hero_bitmap_ocr'] = {'price': '889', 'minimum_confidence': {'price': 0.5}}
                freeze_render_revision(reviewed, 200)
                reviewed['hero_bitmap_ocr']['human_reviews'] = {'price': {'confirmed': True}}
                self.assertEqual(render_order_errors(reviewed, 250), [])
                for field, changed_value in [('price', '999'), ('image_file', '/other.png'),
                                              ('minimum_confidence', {'price': 0.1})]:
                    changed_review = copy.deepcopy(reviewed)
                    changed_review['hero_bitmap_ocr'][field] = changed_value
                    self.assertTrue(render_order_errors(changed_review, 250))
                for change in ('price', 'layout', 'authorization', 'image', 'unknown'):
                    candidate = copy.deepcopy(baseline)
                    changed = copy.deepcopy(content)
                    photo.write_bytes(b'first')
                    if change == 'price': changed['price'] = '999'
                    if change == 'layout': candidate['modules'][0]['asset_sha256'] = 'new-asset'
                    if change == 'authorization': candidate['modules'][0]['allowed_css_overrides'].append({'property': 'height'})
                    if change == 'image': photo.write_bytes(b'second')
                    if change == 'unknown': changed['new_requirement'] = 'must not be ignored'
                    cp.write_text(json.dumps(changed))
                    self.assertTrue(render_order_errors(candidate, 150))
                    candidate['frozen_at_ns'] = 300
                    freeze_render_revision(candidate, 300)
                    self.assertEqual(candidate['render_revision']['required_after_ns'], 300)
                    self.assertTrue(render_order_errors(candidate, 150))
                    self.assertEqual(render_order_errors(candidate, 350), [])

    def test_legacy_is_not_grandfathered(self):
        self.assertTrue(render_order_errors({'frozen_at_ns': 200}, 150))
        self.assertEqual(render_order_errors({'frozen_at_ns': 200}, 250), [])


if __name__ == '__main__':
    unittest.main()
