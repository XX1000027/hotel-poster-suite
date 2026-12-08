import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


VALIDATOR = Path("/__HOTEL_POSTER_SUITE__/agent") / "hooks/poster-module-validator.py"
SPEC = importlib.util.spec_from_file_location("poster_module_validator", VALIDATOR)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)


PASS_HTML = """<!doctype html><html><head><style>
.poster{width:790px}
.sec-center .title{font:500 32px/1 "Songti SC",serif;white-space:nowrap;color:#3a2818}
.sec-center .body{font:400 24px/1.6 "PingFang SC",sans-serif;color:#3a2818;width:540px}
</style></head><body><main class="poster">
<section class="z1-sec" data-copy-module="zone1" data-zone1-section-id="s1"><div class="sec-center">
<h3 class="title">古城庭院</h3><p class="body">院落与古城街巷相连</p>
</div></section></main></body></html>"""


class Zone1ModuleValidatorTests(unittest.TestCase):
    def test_opener_presentation_is_not_owned_by_zone1_validator(self):
        opener = '<h1 class="opener__name"><span aria-hidden="true"></span>酒店名称</h1>'
        html = PASS_HTML.replace('<main class="poster">', f'<main class="poster">{opener}')
        self.assertEqual(MODULE.validate_zone1(Path("zone1-fixture.html"), html), [])

    def test_opener_content_inside_narrative_section_is_still_rejected(self):
        broken = PASS_HTML.replace("院落与古城街巷相连", "民宿名称：示例酒店")
        errors = MODULE.validate_zone1(Path("zone1-fixture.html"), broken)
        self.assertTrue(any("被放进 narrative section" in error for error in errors))

    def test_canonical_oriental_s1_asset_passes(self):
        asset = Path(__file__).parents[1] / "assets/zone1-oriental-s1-double-landscape.html"
        self.assertEqual(MODULE.validate_zone1(asset, MODULE.read_html(asset)), [])

    def test_canonical_narrative_section_passes(self):
        self.assertEqual(MODULE.validate_zone1(Path("zone1-fixture.html"), PASS_HTML), [])

    def test_split_triple_assets_are_single_sections_and_pass(self):
        assets = Path(__file__).parents[1] / "assets"
        for name in (
            "zone1-triple-portrait.html",
            "zone1-landscape-plus-triple-portrait.html",
        ):
            asset = assets / name
            html = MODULE.read_html(asset)
            self.assertEqual(html.count("data-zone1-section-id="), 1, name)
            self.assertEqual(MODULE.validate_zone1(asset, html), [], name)

    def test_triple_gap_16_pass(self):
        asset = Path(__file__).parents[1] / "assets" / "zone1-landscape-plus-triple-portrait.html"
        self.assertEqual(MODULE.validate_zone1(asset, MODULE.read_html(asset)), [])

    def test_triple_gap_16_fail(self):
        asset = Path(__file__).parents[1] / "assets" / "zone1-landscape-plus-triple-portrait.html"
        broken = MODULE.read_html(asset).replace("gap:16px", "gap:12px")
        errors = MODULE.validate_zone1(Path("zone1-triple-gap-fail.html"), broken)
        self.assertTrue(any("image gap must be 16px" in error for error in errors))

    def test_catalog_only_asset_fail_is_rejected(self):
        html = '<meta name="asset-role" content="catalog-only"><main class="poster"></main>'
        errors = MODULE.validate_zone1(Path("zone1-catalog.html"), html)
        self.assertTrue(any("catalog-only asset is not selectable" in error for error in errors))

    def test_independent_canonical_assets_pass_as_single_sections(self):
        assets = Path(__file__).parents[1] / "assets"
        names = (
            "zone1-single-landscape.html",
            "zone1-double-landscape-stack.html",
            "zone1-four-landscape-1l2s1l.html",
            "zone1-top1-bottom2.html",
            "zone1-top2-bottom1.html",
            "zone1-split3.html",
            "zone1-style5-embedded-copy.html",
            "zone1-style5-embedded-copy-mirror.html",
        )
        for name in names:
            asset = assets / name
            html = MODULE.read_html(asset)
            self.assertEqual(html.count("data-zone1-section-id="), 1, name)
            self.assertEqual(MODULE.validate_zone1(asset, html), [], name)

    def test_zero_loss_asset_extraction_pass(self):
        skill = Path(__file__).parents[1]
        result = subprocess.run(
            ["python3", str(skill / "scripts/validate_asset_extractions.py"), "--manifest", str(skill / "references/asset-extraction-manifest.json"), "--report", "/tmp/zone1-zero-loss-test-report.json"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_zero_loss_asset_extraction_fail(self):
        skill = Path(__file__).parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "assets").mkdir()
            (root / "references").mkdir()
            (root / "assets/source.html").write_text('<style>.x{gap:12px}</style><img src="a">', encoding="utf-8")
            (root / "assets/target.html").write_text('<style>.x{gap:16px}</style><div data-zone1-section-id="s"><img src="a"></div>', encoding="utf-8")
            manifest = {"mappings": [{"target": "assets/target.html", "source": "assets/source.html", "copy_anchor": None, "selectors": [".x"]}]}
            manifest_path = root / "references/manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            result = subprocess.run(
                ["python3", str(skill / "scripts/validate_asset_extractions.py"), "--manifest", str(manifest_path), "--report", str(root / "report.json")],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("CSS differs for .x", result.stdout)

    def test_canonical_asset_routing_pass(self):
        skill = Path(__file__).parents[1]
        result = subprocess.run(
            [
                "python3",
                str(skill / "scripts/validate_canonical_asset_routing.py"),
                "--routing",
                str(skill / "references/canonical-asset-routing.json"),
                "--report",
                "/tmp/zone1-canonical-routing-test-report.json",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        routing = json.loads((skill / "references/canonical-asset-routing.json").read_text())
        self.assertIn(f"canonical asset routing: {len(routing['routes'])} routes", result.stdout)

    def test_canonical_asset_routing_fail(self):
        skill = Path(__file__).parents[1]
        source = json.loads(
            (skill / "references/canonical-asset-routing.json").read_text(encoding="utf-8")
        )
        source["routes"][0]["identity_token"] = "missing-layout-token"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            routing = root / "broken-routing.json"
            report = root / "report.json"
            routing.write_text(json.dumps(source), encoding="utf-8")
            result = subprocess.run(
                [
                    "python3",
                    str(skill / "scripts/validate_canonical_asset_routing.py"),
                    "--routing",
                    str(routing),
                    "--root",
                    str(skill),
                    "--report",
                    str(report),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("identity token missing", result.stdout)

    def test_visible_wireframe_number_is_rejected(self):
        broken = PASS_HTML.replace("院落与古城街巷相连", "1. 院落与古城街巷相连")
        errors = MODULE.validate_zone1(Path("zone1-fixture.html"), broken)
        self.assertTrue(any("线框结构序号" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
