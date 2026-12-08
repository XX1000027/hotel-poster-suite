"""Retained N-title fix and regression coverage for withdrawn skip mechanisms."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import poster_asset_harness as harness

HOOKS = Path('/__HOTEL_POSTER_SUITE__/agent/hooks')
spec = importlib.util.spec_from_file_location('module_validator', HOOKS / 'poster-module-validator.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def sample(theme):
    return '''<!doctype html><html><head><style>
.poster{width:790px;overflow:hidden;color:#543921}
.package-section{padding-top:100px}
.public-section{padding-top:100px}
.rooms-section{padding-top:100px}
.notice-section{padding-top:100px;padding-bottom:80px}
</style></head><body><div class="poster" data-style-variant="THEME">
<!-- VALIDATOR-OPTOUT: canonical-structure | reason: isolated migration fixture -->
<!-- DECISION: hero = none | signal: fixture | cite: test -->
<!-- DECISION: package = fixture | signal: fixture | cite: test -->
<!-- DECISION: zone1 = fixture | signal: fixture | cite: test -->
<!-- DECISION: rooms = fixture | signal: fixture | cite: test -->
<section class="package-section"></section><section class="public-section"></section>
<section class="rooms-section"></section><section class="notice-section">纳主·藏邸</section>
</div></body></html>'''.replace('THEME', theme)


class LegacyDelegationTests(unittest.TestCase):
    def test_explicit_execution_is_independent_of_path_and_theme(self):
        with tempfile.TemporaryDirectory(prefix='poster-entry-') as folder:
            for theme in ('default', 'oriental'):
                path = Path(folder) / (theme + '.html')
                command = harness.legacy_poster_validator_command(path, [])
                self.assertIn('--full-poster', command)
                path.write_text(sample(theme))
                good = subprocess.run(command, capture_output=True, text=True)
                self.assertTrue(harness.legacy_poster_validator_passed(good.returncode, good.stdout), good.stdout)
                path.write_text(sample(theme).replace('width:790px', 'width:900px'))
                bad = subprocess.run(command, capture_output=True, text=True)
                self.assertNotEqual(bad.returncode, 0, bad.stdout)
                path.unlink()
                missing = subprocess.run(command, capture_output=True, text=True)
                self.assertNotEqual(missing.returncode, 0)

    def test_layout_l_internal_padding_is_not_external_gap(self):
        html = sample('default').replace('</style>', '.combined-block{padding:32px 40px 34px}</style>').replace('<section class="package-section"></section>', '<section class="package-section"><div class="single-price-roomlist"></div><div class="combined-block">政策</div></section>')
        good = self.run_old(html)
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        for css, message in [('padding:32px 40px 0', 'padding-bottom'), ('padding:32px 40px 34px;margin-bottom:-34px', 'negative margin')]:
            bad = self.run_old(html.replace('padding:32px 40px 34px', css))
            self.assertEqual(bad.returncode, 2, bad.stdout + bad.stderr)
            self.assertIn(message, bad.stdout)

    def test_skipped_or_empty_success_cannot_pass_harness(self):
        for code, output in ((0, ''), (0, '[POSTER-CHECK] skipped: not selected'),
                             (2, '[POSTER-CHECK] passed')):
            self.assertFalse(harness.legacy_poster_validator_passed(code, output))
        with tempfile.TemporaryDirectory(prefix='poster-entry-') as folder:
            path = Path(folder) / 'index.html'
            path.write_text(sample('default'))
            skipped = subprocess.run([sys.executable, str(HOOKS / 'poster-validator.py'), str(path)],
                                     capture_output=True, text=True)
            self.assertIn('[POSTER-CHECK] skipped:', skipped.stdout)
            self.assertFalse(harness.legacy_poster_validator_passed(skipped.returncode, skipped.stdout))

    def run_old(self, html, delegated=False, extra_args=()):
        # Match the legacy path trigger; these are isolated checker fixtures,
        # not approved poster designs or a replacement for browser validation.
        with tempfile.TemporaryDirectory(prefix='full-poster-migration-') as folder:
            path = Path(folder) / 'index.html'
            path.write_text(html)
            args = [sys.executable, str(HOOKS / 'poster-validator.py'), str(path)]
            if delegated:
                args.append('--covered-by-full-poster')
            args.extend(extra_args)
            return subprocess.run(args, capture_output=True, text=True)

    def test_both_themes_valid_and_each_mutation_still_blocked_by_owner(self):
        mutations = {
            'width': ('width:790px', 'width:789px', '期望宽度'),
            'black': ('#543921', '#000000', '纯黑'),
            'middledot': ('纳主·藏邸', '纳主 · 藏邸', '两侧出现空格'),
        }
        for theme in ('default', 'oriental'):
            good = sample(theme)
            with self.subTest(theme=theme, case='pass'):
                self.assertEqual(module.validate_full_poster(Path('index.html'), good), [])
                self.assertEqual(self.run_old(good).returncode, 0)
                self.assertEqual(self.run_old(good, True).returncode, 0)
            for name, (before, after, message) in mutations.items():
                with self.subTest(theme=theme, case=name):
                    bad = good.replace(before, after)
                    errors = module.validate_full_poster(Path('index.html'), bad)
                    self.assertTrue(any(message in error for error in errors), errors)
                    self.assertEqual(self.run_old(bad).returncode, 2)
                    self.assertEqual(self.run_old(bad, True).returncode, 2)
                    # In the real harness a failed owner NEVER authorizes skipping.
                    command = harness.legacy_poster_validator_command(Path('index.html'),
                        [{'validator': 'full-poster', 'exit_code': 2}])
                    self.assertNotIn('--covered-by-full-poster', command)

    def test_missing_failed_or_unrelated_owner_cannot_delegate(self):
        for results in ([], [{'validator': 'rooms', 'exit_code': 0}],
                        [{'validator': 'full-poster'}],
                        [{'validator': 'full-poster', 'exit_code': 0},
                         {'validator': 'full-poster', 'exit_code': 2}]):
            self.assertNotIn('--covered-by-full-poster',
                harness.legacy_poster_validator_command(Path('index.html'), results))
        self.assertNotIn('--covered-by-full-poster', harness.legacy_poster_validator_command(
            Path('index.html'), [{'validator': 'full-poster', 'exit_code': 0}]))

    def test_unmigrated_checks_remain_active(self):
        for theme in ('default', 'oriental'):
            for before, after in [('overflow:hidden', 'overflow:visible'),
                                  ('纳主·藏邸', '入住 / 离店'),
                                  ('DECISION: rooms', 'REMOVED: rooms')]:
                with self.subTest(theme=theme, before=before):
                    self.assertEqual(self.run_old(sample(theme).replace(before, after), True).returncode, 2)

    def test_package_n_title_handoff_both_themes(self):
        root = Path('/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets')
        for theme, asset in [('default', root / 'package-N-dense-exchange-split.html'),
                             ('oriental', root / 'oriental/package-N-oriental.html')]:
            plan = {'modules': [{'id': 'package-main', 'asset': str(asset)}],
                    'preflight': {'module_titles': {'package': 'none'}, 'poster_style': {'id': theme}}}
            command = harness.legacy_poster_validator_command(Path('index.html'), [], plan,
                                                             plan_and_output_validated=True)
            self.assertIn('--package-title-none', command)
            # No blanket canonical opt-out: other legacy checks still execute.
            html = sample(theme).replace('VALIDATOR-OPTOUT:', 'NO-OPTOUT:')
            old = self.run_old(html)
            migrated = self.run_old(html, extra_args=('--package-title-none',))
            self.assertIn('section title "套餐详情" 缺失', old.stdout)
            self.assertNotIn('section title "套餐详情" 缺失', migrated.stdout)
            self.assertIn('section title "房型介绍" 缺失', migrated.stdout)
            self.assertIn('section title "购买须知" 缺失', migrated.stdout)
            self.assertEqual(migrated.returncode, 2)
            self.assertEqual(harness.validate_poster_theme_and_titles(plan,
                f'<div class="poster" data-style-variant="{theme}"></div>'), [])
            invented = f'<div class="poster" data-style-variant="{theme}"><header data-module-title="package"></header></div>'
            self.assertTrue(harness.validate_poster_theme_and_titles(plan, invented))
            # A failed validation, standard state, non-N asset or mixed families
            # must never authorize suppressing the missing Package title.
            self.assertNotIn('--package-title-none', harness.legacy_poster_validator_command(Path('index.html'), [], plan))
            plan['preflight']['module_titles']['package'] = 'standard'
            self.assertTrue(harness.validate_poster_theme_and_titles(plan,
                f'<div class="poster" data-style-variant="{theme}"></div>'))
            self.assertNotIn('--package-title-none', harness.legacy_poster_validator_command(Path('index.html'), [], plan, plan_and_output_validated=True))

            plan['preflight']['module_titles']['package'] = 'none'
            plan['modules'].append({'id': 'package-other', 'asset': str(root / 'package-B.html')})
            self.assertNotIn('--package-title-none', harness.legacy_poster_validator_command(Path('index.html'), [], plan, plan_and_output_validated=True))

    def test_withdrawn_font_flag_cannot_disable_legacy_scan(self):
        for theme in ('default', 'oriental'):
            html = sample(theme).replace('</style>', '.unused{font-family:"微软雅黑"}</style>')
            self.assertIn('禁用装饰字体', self.run_old(html).stdout)
            self.assertEqual(self.run_old(html, extra_args=('--covered-visible-fonts',)).returncode, 2)
            self.assertEqual(self.run_old(html.replace('overflow:hidden', 'overflow:visible'),
                                         extra_args=('--covered-visible-fonts',)).returncode, 2)


if __name__ == '__main__':
    unittest.main()
