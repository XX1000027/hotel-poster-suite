"""Exercise section routing through the real Full Poster preflight entrypoint."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_asset_harness as harness


class Zone1SectionRoutingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)

    def plan(self, theme, sections):
        assets = ROOT.parent / 'hotel-poster-zone1-narrative/assets'
        recipes = {
            'layout-5mosaic-3p2l': ('zone1-5mosaic-mixed-orientation.html', 'layout-5mosaic', 'ph'),
            'double-stack': ('zone1-double-landscape-stack.html', 'layout-landscape-stack', 'ph'),
            'layout-triple': ('zone1-triple-portrait.html', 'layout-triple', 'layout-triple__photo'),
        }
        groups, modules, decisions, content = {}, [], [], []
        counts = {}
        for index, (layout, landscape, portrait) in enumerate(sections, 1):
            sid, group = f'z1-s{index}', f's{index}'
            images = []
            for orientation, count, size in [('landscape', landscape, (30, 20)), ('portrait', portrait, (20, 30))]:
                for number in range(count):
                    path = self.work / f'{group}-{orientation}-{number}.png'
                    # Synthetic source-pixel fixtures, never hotel artwork.
                    Image.new('RGB', size).save(path)
                    images.append({'path': str(path), 'orientation': orientation})
                    counts[orientation] = counts.get(orientation, 0) + 1
            groups[group] = {'images': images}
            decisions.append({'section_id': sid, 'image_group': group,
                              'image_signature': {'landscape': landscape, 'portrait': portrait},
                              'eligible_layouts': [layout], 'selected': layout,
                              'reasons': ['Route this section independently from other sections.']})
            content.append({'id': sid, 'title': None, 'body': '测试来源正文'})
            if layout in recipes:
                filename, root, child = recipes[layout]
                modules.append({'id': f'zone1-s{index}', 'section_id': sid,
                                'asset': str(assets / filename), 'reused_classes': [root, child],
                                'required_selectors': [f'.{root}'],
                                'required_dom_chains': [f'{root}>{child}']})
        image_path = self.work / 'images.json'
        image_path.write_text(json.dumps({'modules': {'zone1': {'groups': groups}}}))
        content_path = self.work / 'content.json'
        content_path.write_text(json.dumps({'version': 1, 'zone1': {'sections': content}}))
        style = {'id': theme}
        if theme == 'oriental':
            style.update(title_accent_component=str(harness.ORIENTAL_TITLE_ACCENT),
                         theme_component=str(harness.ORIENTAL_THEME),
                         hero_style_reference=str(harness.ORIENTAL_HERO_STYLE),
                         module_references={'rooms': str(harness.ORIENTAL_ROOMS_REFERENCE),
                                            'notice': str(harness.ORIENTAL_NOTICE_REFERENCE)})
        return {'version': 1, 'modules': modules, 'content_contract': str(content_path),
                'preflight': {'version': 1, 'poster_style': style, 'module_titles': {'zone1': 'none'},
                              'zone1': {'photo_signature': counts,
                                        'composition': [s[0] for s in sections],
                                        'layout_decisions': decisions, 'opener_title_mode': 'single',
                                        'opener_title': {'source': '测试酒店', 'display_lines': ['测试酒店'],
                                                         'font_size_px': 44}}}}, image_path

    def test_single_mosaic_passes_full_preflight_both_styles(self):
        for theme in ('default', 'oriental'):
            with self.subTest(theme=theme):
                plan, images = self.plan(theme, [('layout-5mosaic-3p2l', 2, 3)])
                self.assertEqual(harness.preflight_errors(plan, images)[0], [])

    def test_separate_sections_are_not_merged_into_one_recipe(self):
        for theme in ('default', 'oriental'):
            with self.subTest(theme=theme):
                plan, images = self.plan(theme, [('double-stack', 2, 0), ('layout-triple', 0, 3)])
                self.assertEqual(harness.preflight_errors(plan, images)[0], [])

    def test_three_portraits_do_not_forbid_another_text_section(self):
        for theme in ('default', 'oriental'):
            with self.subTest(theme=theme):
                plan, images = self.plan(theme, [('layout-triple', 0, 3), ('text-only', 0, 0)])
                self.assertEqual(harness.preflight_errors(plan, images)[0], [])

    def test_wrong_five_photo_choice_still_fails_both_styles(self):
        for theme in ('default', 'oriental'):
            with self.subTest(theme=theme):
                plan, images = self.plan(theme, [('layout-5mosaic-3p2l', 2, 3)])
                decision = plan['preflight']['zone1']['layout_decisions'][0]
                decision['eligible_layouts'].append('legacy-sequence')
                decision['selected'] = 'legacy-sequence'
                errors = harness.preflight_errors(plan, images)[0]
                self.assertEqual(len(errors), 1, errors)
                self.assertIn('mixed_five_mosaic_override', errors[0])
                authorized = copy.deepcopy(plan)
                authorized['preflight']['zone1']['layout_decisions'][0]['mixed_five_mosaic_override'] = {
                    'authorized_by': 'current-user', 'reason': 'Explicit test-only user choice.'}
                self.assertEqual(harness.preflight_errors(authorized, images)[0], [])

    def test_source_photo_count_check_is_preserved(self):
        for theme in ('default', 'oriental'):
            with self.subTest(theme=theme):
                plan, images = self.plan(theme, [('layout-5mosaic-3p2l', 2, 3)])
                plan['preflight']['zone1']['photo_signature']['landscape'] = 3
                errors = harness.preflight_errors(plan, images)[0]
                self.assertEqual(len(errors), 1, errors)
                self.assertIn('does not match preflight', errors[0])


if __name__ == '__main__':
    unittest.main()
