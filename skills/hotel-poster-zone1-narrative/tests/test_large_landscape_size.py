"""Source asset geometry regression; does not claim browser visual review."""
import re
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

def height(text, selector):
    blocks = re.findall(re.escape(selector) + r'\s*\{([^}]+)\}', text)
    return re.search(r'height\s*:\s*([\d.]+)px', blocks[-1]).group(1)

class LargeLandscape(unittest.TestCase):
    def test_shared_large_images(self):
        base = ROOT/'hotel-poster-zone1-narrative/assets'
        css = (base/'zone1-canonical-layouts.css').read_text()
        self.assertEqual(height(css, '.layout-landscape-stack .ph'), '380')
        for suffix in ('', '-v2'):
            self.assertEqual(height((base/f'modern/zone1-modern-top1-bottom2{suffix}.html').read_text(), '.layout-1t2b .top'), '380')
            f = ROOT/f'hotel-poster-zone2-facilities/assets/modern/zone2-modern-3c{suffix}.html'
            self.assertEqual(height(f.read_text(), '.f3c .modern-z2-top'), '380')

    def test_old_height_rejected(self):
        self.assertNotEqual(height('.layout-1t2b .top{height:455.6758px}', '.layout-1t2b .top'), '380')
