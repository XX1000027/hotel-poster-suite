import importlib.util,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('module_validator',Path("/__HOTEL_POSTER_SUITE__/agent") / 'hooks/poster-module-validator.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
class ScopeTests(unittest.TestCase):
 def check(self,html):return any('`<img>`' in e for e in v.validate_rooms(Path('test.html'),html))
 def test_background_outside_cards(self):self.assertFalse(self.check('<section><img src="backdrop"><div class="rooms"><article class="room"><div data-bg></div></article></div></section>'))
 def test_bad_card_image(self):self.assertTrue(self.check('<div class="rooms"><article class="room"><img src="room"></article></div>'))
 def test_outside_after_cards(self):self.assertFalse(self.check('<div class="rooms"><article class="room"></article></div><img src="other">'))
 def test_no_scope(self):self.assertTrue(self.check('<img src="room">'))
if __name__=='__main__':unittest.main()
