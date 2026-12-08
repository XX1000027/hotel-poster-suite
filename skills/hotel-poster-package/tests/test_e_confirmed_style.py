import re,unittest
from pathlib import Path
H=Path(__file__).resolve().parents[1]
REGRESSION_CASES=['package-e-confirmed-pass','package-e-old-style-fail']
def errors(html):
 def block(selector):
  m=re.search(re.escape(selector)+r'\s*\{([^}]+)\}',html);return m.group(1) if m else ''
 checks={
 'name weight and leading':'600 26px/1.4' in block('.tier__name'),
 'header direction':'linear-gradient(to left' in block('.tier__header'),
 'header height':'78px' in block('.tier__header'),
 'footer gradient':all(x in block('.tier-benefits-module') for x in ['linear-gradient','72%','100%']),
 'benefits transparent':'background:transparent' in block('.benefits'),
 'rules bottom space':'32px 24px 0' in block('.tier-rules'),
 'single footer space':'padding-bottom:32px' in block('.tier-benefits-module'),
 'suffix break':'display:block' in block('.tier__name-suffix') and 'white-space:nowrap' in block('.tier__name-suffix'),
 'runtime included':'src="package-e-name-break.js"' in html}
 return [k for k,v in checks.items() if not v]
class ConfirmedE(unittest.TestCase):
 def test_pass(self):self.assertEqual(errors((H/'assets/package-E-shanxuepan.html').read_text()),[])
 def test_fail(self):
  s=(H/'assets/package-E-shanxuepan.html').read_text()
  for old,new in [('600 26px/1.4','500 26px/1'),('linear-gradient(to left','linear-gradient(to right'),('32px 24px 0','32px 24px 80px'),('padding-bottom:32px','padding-bottom:80px'),('display:block;white-space:nowrap','display:inline;white-space:normal')]:
   with self.subTest(old=old):self.assertTrue(errors(s.replace(old,new)))
if __name__=='__main__':unittest.main()
