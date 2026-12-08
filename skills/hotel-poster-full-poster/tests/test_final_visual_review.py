import copy
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from final_visual_review import validate_final,module_hash,digest,CHECKS

class FinalReview(unittest.TestCase):
    def test_freshness(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);image=root/'image.png';image.write_bytes(b'photo')
            html=root/'index.html'
            baseline='<style>.z1-cutout{color:white}.modern-package-c .right{display:flex}</style><section data-copy-module="zone1"><img src="image.png"><div>source copy</div></section><section data-copy-module="package" class="modern-package-c">benefits</section><p>notice</p>'
            html.write_text(baseline)
            self.assertTrue(validate_final({},html)) # missing-fail
            plan={'final_visual_review':{}}
            for m,checks in CHECKS.items():
                plan['final_visual_review'][m]={'status':'reviewed','module_sha256':module_hash(html,m),'evidence_path':str(image),'evidence_sha256':digest(image),'observations':{k:'actual observation' for k in checks}}
            self.assertEqual([],validate_final(plan,html)) # current-pass
            html.write_text(baseline.replace('notice','changed notice'))
            self.assertEqual([],validate_final(plan,html)) # unrelated-change-pass
            html.write_text(baseline.replace('source copy','changed source copy'))
            errors=validate_final(plan,html);self.assertTrue(any('zone1 changed' in x for x in errors));self.assertFalse(any('package changed' in x for x in errors)) # module-change-fail
            html.write_text(baseline);image.write_bytes(b'new photo');self.assertTrue(validate_final(plan,html)) # image-change-fail

if __name__=='__main__':unittest.main()
