"""Real PDF table fixtures: vertically centered labels must not truncate cells.

Run with the configured PDF Python runtime (pdfplumber + reportlab).
"""
import importlib.util
from pathlib import Path
import tempfile
import unittest
import subprocess

spec = importlib.util.spec_from_file_location('table_source', Path(__file__).resolve().parents[1] / 'scripts/extract_package_table_source.py')
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)


class TableSourceTests(unittest.TestCase):
    def make_pdf(self, path, centered=True):
        from reportlab.pdfgen.canvas import Canvas
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont
        pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
        c = Canvas(str(path), pagesize=(600, 800))
        c.setFont('STSong-Light', 12)
        for x in (30, 210, 570): c.line(x, 100, x, 760)
        for y in (100, 170, 650, 760): c.line(30, y, 570, y)
        c.drawString(40, 710, '套餐sku 01')
        c.drawString(220, 735, '价格：899元2晚')
        c.drawString(220, 710, '房型：测试房型')
        c.drawString(40, 405 if centered else 620, '共同权益or单店权益')
        for i in range(12): c.drawString(220, 620 - i * 36, f'Benefit-{i+1:02}')
        c.drawString(40, 125, '使用政策')
        c.drawString(220, 125, 'Policy-only')
        c.save()

    def test_centered_and_top_labels_preserve_all_twelve_items(self):
        for centered in (True, False):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'table.pdf'; self.make_pdf(path, centered)
                text = source.extract(path)
                shared = text.split('共同权益or单店权益\n')[1].split('使用政策')[0]
                self.assertEqual([line for line in shared.splitlines() if line], [f'Benefit-{i+1:02}' for i in range(12)])
                self.assertNotIn('Policy-only', shared)
                self.assertNotIn('899', shared)

    def test_missing_table_is_not_guessed_from_text(self):
        from reportlab.pdfgen.canvas import Canvas
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'plain.pdf'
            c = Canvas(str(path)); c.drawString(10, 100, 'Unstructured source'); c.save()
            with self.assertRaisesRegex(ValueError, 'cannot identify'):
                source.extract(path)

    def test_compatibility_glyphs_and_parentheses(self):
        self.assertEqual(source.canonical_text('【⻝】双⼈早餐；免费停⻋位（体验）⸺两晚'), '【食】双人早餐；免费停车位（体验）——两晚')


def load_tests(loader, tests, pattern):
    if importlib.util.find_spec('pdfplumber') and importlib.util.find_spec('reportlab'):
        return tests
    def run_pdf_runtime():
        runtime = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3'
        result = subprocess.run([str(runtime), str(Path(__file__).resolve())], capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
    return unittest.TestSuite([unittest.FunctionTestCase(run_pdf_runtime)])


if __name__ == '__main__':
    unittest.main()
