import importlib.util
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('validator', ROOT/'scripts/validate_package_html.py')
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
class IdentityTests(unittest.TestCase):
    def test_c_is_not_a(self):
        html=(ROOT/'assets/modern/package-C-modern.html').read_text()
        self.assertFalse(v.has_layout_a(html))
        self.assertEqual(v.validate_layout_a(html, '.room-text{font:24px serif}'), [])
    def test_a_still_checked(self):
        html=(ROOT/'assets/package-A-yuemushan.html').read_text()
        self.assertTrue(v.has_layout_a(html))
        self.assertTrue(v.validate_layout_a(html, '.room-text{display:block;font:30px serif}'))
    def test_css_and_comment_do_not_identify_layout(self):
        self.assertFalse(v.has_layout_a('<style>.card__col{}</style><!-- <div data-layout="A"> -->'))
    def test_declared_broken_a_still_checked(self):
        self.assertTrue(v.has_layout_a('<section data-layout="A"><p class="room-text">房型</p></section>'))
if __name__=='__main__':unittest.main()
