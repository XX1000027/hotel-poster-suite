"""Ordinary title wrapping is local; canonical opener has a dedicated owner."""
import importlib.util
from pathlib import Path
import unittest
import tempfile
import sys
import subprocess

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import poster_asset_harness as harness

SPEC = importlib.util.spec_from_file_location('module_titles', Path("/__HOTEL_POSTER_SUITE__/agent") / 'hooks/poster-module-validator.py')
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class ModuleTitleWrapTests(unittest.TestCase):
    def test_standard_module_titles_reject_nested_breaks_in_both_themes(self):
        for theme in ('default', 'oriental'):
            for owner in ('package', 'zone2', 'rooms', 'notice'):
                plan = {'preflight': {'poster_style': {'id': theme},
                                      'module_titles': {owner: 'standard'}}}
                accent = '<i class="oriental-title-accent"></i>' if theme == 'oriental' else ''
                prefix = f'<div class="poster" data-style-variant="{theme}"><header class="section-title" data-module-title="{owner}">{accent}'
                for cn, en, fails in [('<span>标题</span>', 'TITLE', False),
                                      ('标题<br>续行', 'TITLE', True),
                                      ('<span>标题</span><br/>续行', 'TITLE', True),
                                      ('标题', '<span>TI</span><BR> TLE', True)]:
                    with self.subTest(theme=theme, owner=owner, cn=cn, en=en):
                        html = prefix + f'<h2>{cn}</h2><div class="section-title__en">{en}</div></header></div>'
                        errors = harness.validate_poster_theme_and_titles(plan, html)
                        self.assertEqual(bool(errors), fails, errors)
                        if fails:
                            self.assertTrue(any('forced br' in e for e in errors), errors)

    def test_legacy_entry_reuses_scoped_title_parser(self):
        cases = [
            ('<h2><span>普通标题</span><br/>续行</h2>', True),
            ('<div class="section-copy__title">正文小标题<br>续行</div>', True),
            ('<header class="heading"><h1 class="opener__name" data-opener-title-mode="semantic-two-line">酒店<br>门店</h1></header>', False),
            ('<h2 class="opener__name">冒充<br>标题</h2>', True),
            ('<h2>普通标题</h2>', False),
        ]
        with tempfile.TemporaryDirectory(prefix='full-poster-title-') as folder:
            path = Path(folder) / 'index.html'
            for theme in ('default', 'oriental'):
                for markup, fails in cases:
                    with self.subTest(theme=theme, markup=markup):
                        path.write_text(f'<div class="poster" data-style-variant="{theme}">{markup}</div>')
                        result = subprocess.run([sys.executable, str(Path("/__HOTEL_POSTER_SUITE__/agent") / 'hooks/poster-validator.py'), str(path)], capture_output=True, text=True)
                        self.assertNotIn('Traceback', result.stderr)
                        # Other legacy rules intentionally still apply to these fragments.
                        self.assertEqual('标题内含' in result.stdout, fails, result.stdout)

    def test_opener_not_reported_by_other_modules_or_zone1(self):
        for theme, wrapper in [('default', 'heading'), ('oriental', 'zone1-opener'), ('modern', 'modern-opener')]:
            html = f'<section data-copy-module="zone1" data-style-variant="{theme}"><header class="{wrapper}"><h1 class="opener__name" data-opener-title-mode="semantic-two-line">酒店<br>(古城店)</h1></header></section>'
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'title-scope.html'
                path.write_text(html, encoding='utf-8')
                for name in ('hero', 'package', 'zone1', 'rooms', 'notice', 'public-area'):
                    validator = getattr(module, 'validate_' + name.replace('-', '_'))
                    errors = validator(path, html)
                    self.assertFalse(any('标题内含' in error for error in errors), (theme, name, errors))

    def test_headings_are_checked_only_by_owner(self):
        for owner in ('package', 'zone1', 'zone2', 'rooms', 'notice'):
            html = f'<section data-copy-module="{owner}"><h2>标题<br>续行</h2></section>'
            for target in ('package', 'zone1', 'zone2', 'rooms', 'notice'):
                self.assertEqual(bool(module.check_title_wrap(html, module=target)), owner == target)

    def test_standalone_and_nested_inline_headings_still_fail(self):
        for tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            self.assertEqual(len(module.check_title_wrap(f'<{tag}><span>标题</span><br/>续行<br></{tag}>', module='zone1')), 1)
        self.assertTrue(module.check_title_wrap('<div class="section-copy__title">标题<br>续行</div>', module='zone1'))

    def test_opener_class_cannot_exempt_ordinary_headings(self):
        for html in ('<h1 class="opener__name">假冒<br>标题</h1>', '<header class="heading"><h2 class="opener__name copy-title">正文<br>标题</h2></header>', '<header class="heading"><h2 class="opener__name" data-zone1-copy-title>正文<br>标题</h2></header>', '<section data-copy-module="package"><header class="heading"><h1 class="opener__name">假冒<br>标题</h1></header></section>'):
            self.assertTrue(module.check_title_wrap(html))

    def test_extra_heading_in_opener_still_checked(self):
        self.assertTrue(module.check_title_wrap('<header class="heading"><h1 class="opener__name">酒店<br>门店</h1><h2>额外<br>标题</h2></header>', module='zone1'))

    def test_exemptions_use_class_tokens_not_substrings(self):
        self.assertTrue(module.check_title_wrap('<h2 class="not-room__name">标题<br>续行</h2>', ['room__name']))
        self.assertFalse(module.check_title_wrap('<h2 class="room__name">房型<br>名称</h2>', ['room__name']))

    def test_non_dom_samples_are_not_checked(self):
        self.assertFalse(module.check_title_wrap('<script>"<h1>标题<br>续行</h1>"</script><!-- <h2>标题<br>续行</h2> -->'))

    def test_module_title_owner_and_public_area(self):
        self.assertFalse(module.check_title_wrap('<h2 data-module-title="rooms">标题<br>续行</h2>', module='package'))
        self.assertTrue(module.check_title_wrap('<section data-copy-module="zone1"><h3>标题<br>续行</h3></section>', module='public-area'))


if __name__ == '__main__':
    unittest.main()
