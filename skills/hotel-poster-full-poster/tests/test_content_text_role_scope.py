"""Separate narrative copy from source-bound opener and variable asset labels."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import poster_asset_harness as harness


class TextRoleScopeTests(unittest.TestCase):
    def setUp(self):
        self.contract = {"version": 1, "store": {"name": "测试酒店", "address": "古城路"}, "zone1": {"sections": [{"id": "s1", "title": None, "body": "藏式院落，静享生活。"}]}}
        asset = Path(__file__).resolve().parents[2] / "hotel-poster-zone1-narrative/assets/zone1-oriental-s1-double-landscape.html"
        self.plan = {"modules": [{"id": "zone1-s1", "section_id": "s1", "asset": str(asset)}], "integrity_contract": {"module_copy_contract": {"zone1": {"structural_literals": ["TRANQUILITY"], "semantic_side_labels": [
            {"section_id": "s1", "side": "left", "text": "藏韵", "source_quote": "藏式院落", "reason": "概括建筑"},
            {"section_id": "s1", "side": "right", "text": "静享", "source_quote": "静享生活", "reason": "概括氛围"}
        ]}}}}
        self.html = '<section data-zone1-section-id="s1"><header class="zone1-opener"><h1 class="opener__name">测试酒店</h1><p class="opener__address">古城路</p></header><p data-style-word>TRANQUILITY</p><div class="side--left"><p class="side__title">藏<br>韵</p></div><div class="side--right"><p class="side__title"><span>静</span>享</p></div><p class="section-copy__body">藏式院落，静享生活。</p></section>'

    def test_variable_words_not_asset_sample(self):
        self.assertEqual(harness.validate_content_contract(self.contract, self.html, self.plan), [])

    def test_default_and_oriental_opener(self):
        for wrapper in ("heading", "opener", "zone1-opener"):
            html = f'<section data-zone1-section-id="s1"><header class="{wrapper}"><h1 class="opener__name">测试酒店</h1><p class="opener__address">古城路</p></header><p>藏式院落，静享生活。</p></section>'
            self.assertEqual(harness.validate_content_contract(self.contract, html), [])

    def test_wrong_missing_duplicate_body_or_extra_copy_fail(self):
        for html in (self.html.replace('藏式院落，静享生活。', '改写正文'), self.html.replace('<p class="section-copy__body">藏式院落，静享生活。</p>', ''), self.html.replace('</section>', '<p>藏式院落，静享生活。</p></section>'), self.html.replace('</section>', '<span>额外文字</span></section>')):
            self.assertTrue(any('rendered text differs' in e for e in harness.validate_content_contract(self.contract, html, self.plan)))

    def test_unapproved_changed_or_duplicate_labels_fail(self):
        for html in (self.html.replace('TRANQUILITY', 'HERITAGE'), self.html.replace('藏<br>韵', '古<br>城'), self.html.replace('</section>', '<p data-style-word>TRANQUILITY</p></section>')):
            self.assertTrue(harness.validate_content_contract(self.contract, html, self.plan))

    def test_missing_labels_fail(self):
        for fragment in ('<p data-style-word>TRANQUILITY</p>', '<p class="side__title">藏<br>韵</p>'):
            self.assertTrue(any('count differs' in e for e in harness.validate_content_contract(self.contract, self.html.replace(fragment, ''), self.plan)))

    def test_canonical_address_alias(self):
        self.assertEqual(harness.validate_content_contract(self.contract, self.html.replace('opener__address', 'heading__addr'), self.plan), [])

    def test_no_asset_or_wrong_source_quote_fails(self):
        for change in ('asset', 'quote'):
            plan = copy.deepcopy(self.plan)
            if change == 'asset':
                plan['modules'] = []
            else:
                plan['integrity_contract']['module_copy_contract']['zone1']['semantic_side_labels'][0]['source_quote'] = '不存在的依据'
            self.assertTrue(harness.validate_content_contract(self.contract, self.html, plan))

    def test_wrong_opener_and_extra_opener_text_fail(self):
        for html in (self.html.replace('测试酒店', '别的酒店'), self.html.replace('古城路', '错误地址'), self.html.replace('</header>', '<span>新广告</span></header>')):
            self.assertTrue(harness.validate_content_contract(self.contract, html, self.plan))


if __name__ == '__main__':
    unittest.main()
