"""Exercise the production content checker with the real five-photo asset.

These are in-memory content-contract tests, not visual golden posters.
The existing module unittest discovery runs them for both poster themes.
"""
import copy
from pathlib import Path
import re
import sys
import unittest

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL.parent / 'hotel-poster-full-poster/scripts'))
from poster_asset_harness import ContentContractParser, validate_content_contract


class Zone1ContentContractTests(unittest.TestCase):
    def setUp(self):
        asset = (SKILL / 'assets/zone1-5mosaic-mixed-orientation.html').read_text(encoding='utf-8')
        source_body = re.search(r'<body>(.*?)</body>', asset, re.S).group(1)
        # Use the selected asset's actual section, photos and layout unchanged.
        source_body = source_body.replace('data-zone1-section-id="example-5mosaic-3p2l"',
            'data-zone1-section-id="s2" data-zone1-section-kind="visual-support"')
        self.with_sample = source_body
        self.copy_free, removed = re.subn(
            r'\s*<div class="sec-center" data-copy-source="content-contract">'
            r'<div class="body" data-copy-slot="body">.*?</div></div>', '', source_body, flags=re.S)
        self.assertEqual(removed, 1, 'Asset copy slot changed; review fixture adaptation')
        self.assertEqual(re.findall(r'<img\b[^>]*>', self.copy_free),
                         re.findall(r'<img\b[^>]*>', source_body))
        self.assertEqual(len(re.findall(r'<img\b', self.copy_free)), 5)
        self.assertEqual(self.copy_free.count('data-photo-role="portrait"'), 3)
        self.assertEqual(self.copy_free.count('data-photo-role="landscape"'), 2)
        self.assertIn('data-zone1-layout="layout-5mosaic-3p2l"', self.copy_free)
        self.contract = {'version': 1, 'zone1': {'sections': [
            {'id': 's1', 'kind': 'narrative', 'title': None, 'body': '院落与古城街巷相连'},
            {'id': 's2', 'kind': 'visual-support', 'title': None, 'body': ''},
        ]}}

    def compose(self, section, theme):
        return (f'<main class="poster" data-style-variant="{theme}">'
                '<section class="public-section"><div class="gongqu">'
                '<section data-zone1-section-id="s1"><p>院落与古城街巷相连</p></section>'
                + section + '</div></section></main>')

    def test_zone1_visual_support_mosaic_pass(self):
        for theme in ('default', 'oriental'):
            with self.subTest(theme=theme):
                html = self.compose(self.copy_free, theme)
                self.assertEqual(validate_content_contract(self.contract, html), [])
                parser = ContentContractParser()
                parser.feed(html)
                self.assertEqual([section['id'] for section in parser.sections], ['s1', 's2'])
                self.assertEqual(parser.sections[1]['text'].strip(), '')
                self.assertEqual(parser.sections[1]['title_nodes'], 0)

    def test_zone1_visual_support_invented_copy_fail(self):
        mutations = {
            'asset-sample-body': self.with_sample,
            'invented-body': self.copy_free.replace('</section>', '<p>擅自添加的氛围文案</p></section>'),
            'invented-title': self.copy_free.replace('</section>', '<h3>擅自添加的标题</h3></section>'),
        }
        for theme in ('default', 'oriental'):
            # Establish the same input passes before mutating only the copy.
            self.assertEqual(validate_content_contract(self.contract, self.compose(self.copy_free, theme)), [])
            for name, section in mutations.items():
                with self.subTest(theme=theme, mutation=name):
                    errors = validate_content_contract(self.contract, self.compose(section, theme))
                    self.assertIn('Zone1 s2 rendered text differs from the frozen content contract', errors)
                    if name == 'invented-title':
                        self.assertIn('Zone1 s2 title:null forbids any heading/title node', errors)
            # Altering the contract as well must not legalize invented visual-support copy.
            for field, value in (('title', '擅自添加的标题'), ('body', '擅自添加的正文')):
                with self.subTest(theme=theme, contract_field=field):
                    tampered = copy.deepcopy(self.contract)
                    tampered['zone1']['sections'][1][field] = value
                    self.assertIn('content contract Zone1 s2 visual-support must not invent title/body copy',
                                  validate_content_contract(tampered))


if __name__ == '__main__':
    unittest.main()
