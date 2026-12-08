import importlib.util
import json
from pathlib import Path
import re
import unittest


VALIDATOR = Path("/__HOTEL_POSTER_SUITE__/agent") / "hooks/poster-module-validator.py"
SPEC = importlib.util.spec_from_file_location("poster_module_validator", VALIDATOR)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)


PASS_HTML = """<!doctype html><html><head><style>
.poster{width:790px}.room__header{display:flex;align-items:center;justify-content:space-between;color:#3a3a3a}
.room__name{font-size:32px;font-weight:500;white-space:nowrap}.room__meta{font-size:22px;white-space:nowrap}
.room__photos{display:flex;flex-direction:column;gap:12px}.room__main{width:710px;height:400px}
.room__pair{display:flex;gap:12px}.room__pair>div{flex:1 1 0;min-width:0}[data-bg]{background-position:center bottom}
</style></head><body><main class="poster"><section class="rooms-section"><article class="room">
<header class="room__header"><h3 class="room__name">庭院大床房</h3><p class="room__meta">1张1.8米大床｜40m²</p></header>
<div class="room__photos"><div class="room__main" data-bg></div><div class="room__pair"><div data-bg></div><div data-bg></div></div></div>
</article></section></main></body></html>"""


class RoomsModuleValidatorTests(unittest.TestCase):
    def test_standard_asset_passes_existing_validator(self):
        asset = Path(__file__).parents[1] / "assets/standard/rooms-standard.html"
        self.assertEqual(MODULE.validate_rooms(asset, MODULE.read_html(asset)), [])

    def test_standard_manifest_routes_one_two_and_three_photos(self):
        manifest_path = Path(__file__).parents[1] / "assets/standard/manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["layout_routes"], {
            "1": "single",
            "2": "pair",
            "3": "main-plus-pair",
        })
        self.assertEqual(manifest["layout_dom_contracts"]["single"]["image_roles"], ["main"])
        self.assertEqual(manifest["layout_dom_contracts"]["pair"]["image_roles"], ["pair", "pair"])
        self.assertEqual(manifest["layout_dom_contracts"]["main-plus-pair"]["image_roles"], ["main", "pair", "pair"])
        self.assertEqual(manifest["pair_policy"]["layout"], "side-by-side")
        self.assertEqual(manifest["pair_policy"]["allowed_orientation"], "landscape")
        self.assertNotIn("portrait_height_px", manifest["pair_policy"])
        self.assertEqual(manifest["unsupported_photo_counts"], "reject")
        self.assertEqual(manifest["module_tail_padding_px"], 0)
        self.assertEqual(manifest["optional_components"][0]["path"], "../room-meta-long-parenthetical.html")
        component = manifest_path.parent / manifest["optional_components"][0]["path"]
        self.assertTrue(component.resolve().is_file())

    def test_standard_asset_contains_exact_layout_examples(self):
        asset = Path(__file__).parents[1] / "assets/standard/rooms-standard.html"
        html = asset.read_text(encoding="utf-8")
        cards = re.findall(r'<article class="room" data-room-layout="([^"]+)" data-photo-count="(\d+)"[^>]*>([\s\S]*?)</article>', html)
        self.assertEqual([(layout, count) for layout, count, _ in cards], [
            ("single", "1"),
            ("pair", "2"),
            ("main-plus-pair", "3"),
            ("stack", "2"),
        ])
        for layout, count, fragment in cards:
            self.assertEqual(len(re.findall(r'<div[^>]*\bdata-bg\b', fragment)), int(count), layout)
        pair_fragment = cards[1][2]
        self.assertNotIn('class="room__main"', pair_fragment)
        self.assertIn('class="room__pair"', pair_fragment)
        main_pair_fragment = cards[2][2]
        self.assertIn('class="room__pair" data-photo-orientation="landscape"', pair_fragment)
        self.assertIn('class="room__pair" data-photo-orientation="landscape"', main_pair_fragment)

    def test_standard_asset_has_no_module_tail_padding(self):
        asset = Path(__file__).parents[1] / "assets/standard/rooms-standard.html"
        html = asset.read_text(encoding="utf-8")
        self.assertRegex(html, r"\.rooms\{[^}]*padding:0")

    def test_standard_asset_exposes_room_image_provenance_contract(self):
        asset = Path(__file__).parents[1] / "assets/standard/rooms-standard.html"
        html = asset.read_text(encoding="utf-8")
        self.assertEqual(html.count('data-room-source-group="'), 4)
        self.assertEqual(html.count(" data-bg"), html.count('data-source-image="'))
        self.assertRegex(html, r"\.rooms\{[^}]*gap:60px")
        self.assertRegex(html, r"\.room\{[^}]*gap:20px")
        self.assertNotIn("section-title", html)
        self.assertNotIn("ROOM SELECTION", html)

    def test_rooms_routes_no_longer_use_brand_named_assets(self):
        skill = (Path(__file__).parents[1] / "SKILL.md").read_text(encoding="utf-8")
        full_poster = (Path(__file__).parents[2] / "hotel-poster-full-poster/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("assets/standard/rooms-standard.html", skill)
        self.assertIn("assets/standard/rooms-standard.html", full_poster)
        self.assertNotIn("rooms-{brand}", full_poster)

    def test_full_poster_does_not_repeat_standard_rooms_horizontal_padding(self):
        full_poster = (Path(__file__).parents[2] / "hotel-poster-full-poster/SKILL.md").read_text(encoding="utf-8")
        fixture = (Path(__file__).parents[2] / "hotel-poster-full-poster/tests/fixtures/full-poster-rooms-entry-spacing-pass.html").read_text(encoding="utf-8")
        self.assertIn("`.rooms-section` 固定使用 `padding:100px 0 0`", full_poster)
        self.assertRegex(fixture, r"\.rooms-section\{padding:100px 0 0\}")

    def test_long_meta_component_asset_passes_without_poster_shell(self):
        asset = Path(__file__).parents[1] / "assets/room-meta-long-parenthetical.html"
        self.assertEqual(MODULE.validate_rooms(asset, MODULE.read_html(asset)), [])

    def test_long_meta_component_rejects_missing_divider(self):
        asset = Path(__file__).parents[1] / "assets/room-meta-long-parenthetical.html"
        html = MODULE.read_html(asset).replace('class="room__meta-divider"', 'class="missing-divider"')
        errors = MODULE.validate_rooms(asset, html)
        self.assertTrue(any("隔断线" in error for error in errors))

    def test_complete_rooms_output_still_requires_790px_shell(self):
        broken = PASS_HTML.replace(".poster{width:790px}", ".poster{width:710px}")
        errors = MODULE.validate_rooms(Path("rooms-fixture.html"), broken)
        self.assertTrue(any("790" in error for error in errors))

    def test_canonical_room_card_passes(self):
        self.assertEqual(MODULE.validate_rooms(Path("rooms-fixture.html"), PASS_HTML), [])

    def test_content_fit_sizes_pass_static_range_check(self):
        for size in (30, 28, 26):
            html = PASS_HTML.replace('</style>', f'.room__name--fit{{font-size:{size}px}}</style>')
            html = html.replace('class="room__name"', 'class="room__name room__name--fit"')
            with self.subTest(size=size):
                self.assertEqual(MODULE.validate_rooms(Path("rooms-fixture.html"), html), [])

    def test_content_fit_rejects_sizes_below_minimum(self):
        html = PASS_HTML.replace('</style>', '.room__name--fit{font-size:24px}</style>')
        errors = MODULE.validate_rooms(Path("rooms-fixture.html"), html)
        self.assertTrue(any('32/30/28/26px' in error for error in errors), errors)

    def test_non_bottom_aligned_room_images_are_rejected(self):
        broken = PASS_HTML.replace("background-position:center bottom", "background-position:center center")
        errors = MODULE.validate_rooms(Path("rooms-fixture.html"), broken)
        self.assertTrue(any("居底展示" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
