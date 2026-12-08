"""Facility grids contain independent items; label placement is item-local."""
import importlib.util
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location('zone2_labels', Path("/__HOTEL_POSTER_SUITE__/agent") / 'hooks/poster-module-validator.py')
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


class Zone2ItemLabelTests(unittest.TestCase):
    def check(self, inner):
        return validator.check_zone2_item_labels(inner)

    def test_four_single_items_pass_both_styles(self):
        for theme in ('default', 'oriental'):
            for identified in (False, True):
                cells = ''.join(f'<div class="cell" {("data-zone2-item-id=" + str(i)) if identified else ""}><img src="photo.jpg"><span class="label">项目{i}</span></div>' for i in range(4))
                html = f'<section data-style-variant="{theme}"><article class="facility-grid zone2-frame">{cells}</article></section>'
                self.assertEqual(self.check(html), [])

    def test_multi_photo_title_outside_passes_before_and_after(self):
        photos = '<div class="photo"><img></div><div class="photo"><img></div>'
        label = '<div class="facility__label">咖啡厅</div>'
        for children in (photos + label, label + photos):
            self.assertEqual(self.check(f'<div class="facility">{children}</div>'), [])

    def test_multi_photo_title_inside_single_photo_fails(self):
        for gap in ('', '<!--' + 'x' * 500 + '-->'):
            html = f'<div class="facility"><div class="photo"><img>{gap}<span class="label">咖啡厅</span></div><div class="photo"><img></div></div>'
            self.assertTrue(any('多图类别' in e for e in self.check(html)))

    def test_single_photo_external_title_fails(self):
        html = '<article class="facility"><div class="photo"><img></div><div class="facility__label">茶室</div></article>'
        self.assertTrue(any('单图类别' in e for e in self.check(html)))

    def test_single_photo_overlay_passes(self):
        self.assertEqual(self.check('<article class="facility"><div class="frame-photo"><img><span class="facility-overlay-label">茶室</span></div></article>'), [])

    def test_sibling_items_and_nested_tags_do_not_mix_counts(self):
        one = '<div class="facility"><div class="photo"><img><span class="label">茶室</span></div></div>'
        two = '<div class="facility"><div class="photo"><img></div><div class="photo"><img></div><div class="facility__label">餐厅</div></div>'
        self.assertEqual(self.check(one + two), [])

    def test_item_ids_define_independent_ownership_under_group(self):
        self.assertEqual(self.check('<article class="facility"><div class="cell" data-zone2-item-id="a"><img><span class="label">茶室</span></div><div class="cell" data-zone2-item-id="b"><img><span class="label">餐厅</span></div></article>'), [])

    def test_class_tokens_quotes_and_non_dom_text(self):
        html = "<article class='facility-grid'><div class='cell'><img/><span class='label'>茶室</span></div><div class='cell'><img/><span class='label'>餐厅</span></div></article>"
        self.assertEqual(self.check(html), [])
        self.assertEqual(self.check('<script>"<div class=facility><img><img><span class=label>示例</span></div>"</script>'), [])


if __name__ == '__main__':
    unittest.main()
