import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from poster_asset_harness import parse_css
from hero_subject_review import hero_hash
from unittest.mock import patch
from poster_asset_harness import validate_html_hero_selection

class WorkflowRepairs(unittest.TestCase):
    def test_exchange_title_can_use_registered_single_line(self):
        root=Path("/__HOTEL_POSTER_SUITE__/agent") / 'skills/hotel-poster-hero'
        p={'preflight':{'hero_html':{'layout_id':'html-hero-05','mode':'html-photo','variant':'mixed-single-line','visible_title':'焕森3店通兑','scope_title':''}},'modules':[{'asset':str(root/'assets/layout-05/hero-layout-05.html')}]}
        with patch('hero_subject_review.validate_review',return_value=[]):
            self.assertEqual(validate_html_hero_selection(p),[])
            p['preflight']['hero_html']['scope_title']='3店通兑'
            self.assertTrue(any('single-line' in e for e in validate_html_hero_selection(p)))
    def test_two_line_variant_still_requires_scope_and_exact_asset(self):
        root=Path("/__HOTEL_POSTER_SUITE__/agent") / 'skills/hotel-poster-hero'
        p={'preflight':{'hero_html':{'layout_id':'html-hero-05','mode':'html-photo','variant':'tongdui-two-line','visible_title':'焕森'}},'modules':[{'asset':str(root/'assets/layout-05/hero-layout-05-tongdui.html')}]}
        with patch('hero_subject_review.validate_review',return_value=[]):
            self.assertTrue(any('scope title is required' in e for e in validate_html_hero_selection(p)))
    def test_link_after_inline_wins(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'theme.css').write_text('.head{background:linear-gradient(red,blue);border-left:0}')
            html='<style>.head{background:green;border-left:1px solid white}</style><link rel="stylesheet" href="theme.css">'
            self.assertEqual(parse_css(html,p/'index.html')['.head']['border-left'],'0')
            self.assertEqual(parse_css(html,p/'index.html')['.head']['background'],'linear-gradient(red,blue)')
    def test_inline_after_link_still_wins(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'theme.css').write_text('.head{color:red}')
            html='<link href="theme.css" rel="stylesheet"><style>.head{color:blue}</style>'
            self.assertEqual(parse_css(html,p/'index.html')['.head']['color'],'blue')
    def test_real_package_theme_matches_asset(self):
        p=Path("/__HOTEL_POSTER_SUITE__/agent") / 'skills/hotel-poster-package/assets/wild-luxury/package-N-multi-store-wild-luxury.html'
        css=parse_css(p.read_text(),p)
        self.assertIn('linear-gradient',css['.pkg-dense-head']['background'])
        self.assertEqual(css['.pkg-dense-head>div+div']['border-left'],'0')
    def test_hero_hash_supports_main_and_nested_markup(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'index.html'
            p.write_text('<main data-html-hero-layout="html-hero-05"><svg><image href="x"/><text>A</text></svg><main>x</main><div>B</div></main><section>C</section>')
            a=hero_hash(p)
            p.write_text(p.read_text().replace('<div>B','<div>D'))
            self.assertNotEqual(a,hero_hash(p))
            a=hero_hash(p);p.write_text(p.read_text().replace('<section>C','<section>E'))
            self.assertEqual(a,hero_hash(p))
    def test_hero_hash_rejects_missing_or_multiple_heroes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'index.html'
            for html in ['<main>none</main>','<section data-html-hero-layout="x"></section>'*2]:
                p.write_text(html)
                with self.assertRaises(ValueError):hero_hash(p)
if __name__=='__main__':unittest.main()
