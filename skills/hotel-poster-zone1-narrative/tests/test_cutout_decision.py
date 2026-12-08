import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from validate_cutout_decision import validate

class Decisions(unittest.TestCase):
    def test_cutout_and_separate_reviews(self):
        r = dict(decision='cutout', processed=__file__, reason='轮廓可分离', bottom_crop_review='裁去非关键雪地', composition_review='亮点沿屋檐且无叠压')
        self.assertEqual(validate({'zone1_cutout':r}), [])
        del r['bottom_crop_review']
        self.assertTrue(validate({'zone1_cutout':r}))

    def test_no_silent_fallback(self):
        r = dict(decision='preserve-background', reason='局部出画', bottom_crop_review='保留', composition_review='已查看')
        self.assertTrue(validate({'zone1_cutout':r}))
        r['user_confirmation'] = '这张保留天空'
        self.assertEqual(validate({'zone1_cutout':r}), [])
        r['decision'] = 'pending'
        self.assertTrue(validate({'zone1_cutout':r}))
