"""Title-scope regression only; does not waive exact section-copy validation."""
import importlib.util
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location("harness_opener_scope", SCRIPTS / "poster_asset_harness.py")
harness = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(harness)


class OpenerTitleScopeTests(unittest.TestCase):
    def parse(self, inner, theme="default"):
        parser = harness.ContentContractParser()
        parser.feed(f'<div data-style-variant="{theme}"><section data-zone1-section-id="s1">{inner}<p>正文</p></section></div>')
        return parser.sections[0]

    def opener(self, theme, extra="", tag="h1"):
        wrapper = "zone1-opener" if theme == "oriental" else "heading"
        return f'<header class="{wrapper}"><{tag} class="opener__name">酒店<br>(门店)</{tag}>{extra}</header>'

    def test_canonical_opener_is_not_subtitle_in_both_styles(self):
        for theme in ("default", "oriental"):
            for tag in ("h1", "h2", "div"):
                with self.subTest(theme=theme, tag=tag):
                    result = self.parse(self.opener(theme, tag=tag), theme)
                    self.assertEqual(result["title_nodes"], 0)
                    self.assertIn("酒店(门店)", result["text"])

    def test_extra_headings_inside_and_outside_opener_still_count(self):
        for theme in ("default", "oriental"):
            for extra in ('<h3></h3>', '<div class="copy-title">新增</div>', '<span data-zone1-copy-title>新增</span>'):
                with self.subTest(theme=theme, extra=extra):
                    self.assertEqual(self.parse(self.opener(theme, extra), theme)["title_nodes"], 1)
                    self.assertEqual(self.parse(self.opener(theme) + extra, theme)["title_nodes"], 1)

    def test_class_alone_and_explicit_subtitle_are_not_exempt(self):
        for inner in (
            '<h2 class="opener__name">新增</h2>',
            '<header class="opener"><h2 class="opener__name copy-title">新增</h2></header>',
            '<header class="opener"><h2 class="opener__name" data-zone1-copy-title>新增</h2></header>',
            '<header class="opener"><h2 class="zone1-opener__title">新增</h2></header>',
        ):
            with self.subTest(inner=inner):
                self.assertEqual(self.parse(inner)["title_nodes"], 1)

    def test_duplicate_and_later_section_opener_are_not_exempt(self):
        for theme in ("default", "oriental"):
            opener = self.opener(theme)
            self.assertEqual(self.parse(opener + opener, theme)["title_nodes"], 1)
            parser = harness.ContentContractParser()
            parser.feed(f'<section data-zone1-section-id="s1"><p>正文</p></section><section data-zone1-section-id="s2">{opener}</section>')
            self.assertEqual(parser.sections[1]["title_nodes"], 1)

    def test_sibling_opener_does_not_change_section_count(self):
        parser = harness.ContentContractParser()
        parser.feed(self.opener("default") + '<section data-zone1-section-id="s1"><p>正文</p></section>')
        self.assertEqual(len(parser.sections), 1)
        self.assertEqual(parser.sections[0]["title_nodes"], 0)
        self.assertEqual(parser.sections[0]["text"], "正文")

    def test_contract_gate_keeps_subtitle_and_copy_checks(self):
        contract = {"version": 1, "zone1": {"sections": [{"id": "s1", "title": None, "body": "正文"}]}}
        for theme in ("default", "oriental"):
            html = f'<section data-zone1-section-id="s1">{self.opener(theme)}<p>正文</p></section>'
            errors = harness.validate_content_contract(contract, html)
            self.assertFalse(any("title:null" in e for e in errors), errors)
            # Report item 2 is deliberately not silently waived by item 1's fix.
            self.assertTrue(any("rendered text differs" in e for e in errors), errors)
            errors = harness.validate_content_contract(contract, html.replace('<p>正文', '<h3></h3><p>正文'))
            self.assertTrue(any("title:null" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
