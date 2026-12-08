#!/usr/bin/env python3
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).parents[1] / "scripts" / "tongdui_render_validator.py"
SPEC = importlib.util.spec_from_file_location("tongdui_render_validator", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)
CONTRACT = Path(__file__).parents[1] / "references" / "tongdui-render-contract.json"


def theme(theme_id):
    if theme_id == "oriental":
        return {"id": "oriental", "module_title": "full-poster-oriental", "rooms_header": "rooms-oriental", "package_header": "package-oriental-component", "notice": "notice-oriental"}
    return {"id": "default", "module_title": "full-poster-default", "rooms_header": "rooms-default", "package_header": "package-asset-default", "notice": "notice-default"}


def html(theme_id, mixed=False, room_offset=False):
    oriental = theme_id == "oriental" and not mixed
    root = ' data-style-variant="oriental"' if theme_id == "oriental" else ""
    accent = '<i class="oriental-title-accent"></i>' if oriental else ""
    room_class = "room__header oriental-room__header" if oriental else "room__header"
    package_class = "pkg-dense-head package-b-header--oriental" if oriental else "pkg-dense-head"
    shape = '<i class="oriental-header-shape"></i>' if oriental else ""
    copy_class = ' class="oriental-header-copy"' if oriental else ""
    cn_weight = 700 if oriental else 900
    price_weight = 700 if oriental else 900
    cn_family = '"Songti SC",serif' if oriental else '"FliggyFont",sans-serif'
    fliggy = Path('/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/assets/FliggyFont-Bold.ttf').as_uri()
    songti = Path('/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/assets/SourceHanSerifSC-VF.otf').as_uri()
    return f'''<!doctype html><style>
    @font-face{{font-family:"FliggyFont";src:url("{fliggy}") format("truetype");font-weight:900;font-style:normal;font-display:block}}
    @font-face{{font-family:"Songti SC";src:url("{songti}") format("opentype");font-weight:200 900;font-style:normal;font-display:block}}
    *{{box-sizing:border-box}} body{{margin:0}} .poster{{width:790px}} .section-title{{position:relative}}
    .section-title h2{{font: {cn_weight} 44px/1 {cn_family};margin:0}} .section-title__en{{font:400 22px/1 Arial}}
    .pkg-dense-price-text{{font:{price_weight} 36px/1.2 {cn_family};color:{'#5d453e' if oriental else '#333'}}}
    .oriental-title-accent{{position:absolute;display:block;width:26px;height:30px;background:linear-gradient(#f80,transparent)}}
    .room__header{{width:710px;height:72px}} .room__name{{font:400 32px/1 "Sky Heart Clear Serif SC"}} .room__meta{{font:400 22px/1 "PingFang SC"}}
    .pkg-dense-head{{width:710px;height:{74 if oriental else 68}px;display:flex}} .oriental-header-shape{{display:block;width:1px;height:1px}}
    .oriental-header-copy{{font:500 26px/1 "Sky Heart Clear Serif SC"}}
    .rooms-section .room{{width:710px;margin-left:40px}} .room__main{{width:710px;height:400px;{'margin-left:40px' if room_offset else ''}}}
    .exchange-heading h3{{font:700 44px/1 {cn_family};color:{'#5d453e' if oriental else '#344436'}}}
    .zone1-five .body{{font:400 24px/1.6 {'"Sky Heart Clear Serif SC",serif' if oriental else '"PingFang SC",sans-serif'};color:{'#5d453e' if oriental else '#465443'}}}
    [data-exchange-group]{{margin-top:100px}}
    [data-benefit-icon]{{display:inline-block;width:20px;height:20px}}
    </style><main class="poster"{root}>
    <div class="section-title" data-module-title>{accent}<h2>房型介绍</h2><div class="section-title__en">ROOM TYPES</div></div>
    <p class="pkg-dense-price-text">1晚218元</p>
    <div class="{room_class}"><span class="room__name">房型</span><span class="room__meta">30m²</span></div>
    <div class="{package_class}">{shape}<div><h3{copy_class}>门店&amp;房型</h3></div><div><h3{copy_class}>权益</h3></div></div>
    <section class="rooms-section"><article class="room"><div class="{room_class}"><span class="room__name">房型</span><span class="room__meta">30m²</span></div><div class="room__main"></div></article></section>
    <section data-package-group="p1"{' data-style-variant="oriental"' if theme_id == 'oriental' else ''}><span data-oriental-role="benefit-tag">食{'<i data-benefit-icon="food"></i>' if oriental else ''}</span></section>
    <section data-exchange-group="g1"><header class="exchange-heading"{' data-oriental-zone1="true"' if oriental else ''}><h3>东方门店</h3></header><div class="zone1-five"><div class="body">东方叙事正文</div></div></section>

    </main><body></body>'''


class TongduiThemeRenderTest(unittest.TestCase):
    def run_case(self, theme_id, mixed=False, room_offset=False):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            html_path, plan_path, manifest_path, report_path = root / "index.html", root / "plan.json", root / "manifest.json", root / "report.json"
            html_path.write_text(html(theme_id, mixed, room_offset), encoding="utf-8")
            plan_path.write_text("{}", encoding="utf-8")
            manifest_path.write_text(json.dumps({"visual_theme": theme(theme_id), "package": {}, "exchange_groups": [{"id":"g1"}]}), encoding="utf-8")
            code = MODULE.validate(html_path, plan_path, manifest_path, CONTRACT, report_path)
            return code, json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}

    @unittest.skipUnless(MODULE.chrome_path(), "Chrome/Chromium unavailable")
    def test_default_theme_passes(self):
        code, report = self.run_case("default")
        self.assertEqual(code, 0, report)

    @unittest.skipUnless(MODULE.chrome_path(), "Chrome/Chromium unavailable")
    def test_oriental_theme_passes(self):
        code, report = self.run_case("oriental")
        self.assertEqual(code, 0, report)

    @unittest.skipUnless(MODULE.chrome_path(), "Chrome/Chromium unavailable")
    def test_oriental_theme_rejects_default_components(self):
        code, report = self.run_case("oriental", mixed=True)
        self.assertNotEqual(code, 0)
        self.assertTrue(any(e["rule"].startswith("TD-ORIENTAL") for e in report["errors"]), report)

    @unittest.skipUnless(MODULE.chrome_path(), "Chrome/Chromium unavailable")
    def test_oriental_room_header_offset_is_blocked(self):
        code, report = self.run_case("oriental", room_offset=True)
        self.assertNotEqual(code, 0)
        self.assertIn("TD-ORIENTAL-ROOM-ALIGN-019", {e["rule"] for e in report["errors"]})

    @unittest.skipUnless(MODULE.chrome_path(), "Chrome/Chromium unavailable")
    def test_oriental_mixed_fixture_triggers_zone1_and_benefit_gates(self):
        code, report = self.run_case("oriental", mixed=True)
        self.assertNotEqual(code, 0)
        rules = {e["rule"] for e in report["errors"]}
        self.assertTrue({"TD-ORIENTAL-ZONE1-COVERAGE-020", "TD-ORIENTAL-BENEFIT-ICON-021"}.issubset(rules), report)

    def test_contract_registers_all_oriental_fail_closed_rules(self):
        contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
        self.assertEqual(
            {rule["id"] for rule in contract["oriental_fail_closed_rules"]},
            {"TD-ORIENTAL-ROOM-ALIGN-019", "TD-ORIENTAL-ZONE1-COVERAGE-020", "TD-ORIENTAL-BENEFIT-ICON-021", "TD-ZONE1-MODULE-BINDING-024", "TD-ZONE1-SECTION-GAP-025"},
        )

    def test_probe_declares_oriental_rule_coverage(self):
        probe = MODULE.build_probe({}, {"visual_theme": {"id": "oriental"}, "package": {}, "exchange_groups": []}, json.loads(CONTRACT.read_text(encoding="utf-8")))
        for rule_id in ("TD-ORIENTAL-ROOM-ALIGN-019", "TD-ORIENTAL-ZONE1-COVERAGE-020", "TD-ORIENTAL-BENEFIT-ICON-021"):
            self.assertIn(rule_id, probe)
        self.assertIn("evaluated_rules", probe)

    def test_render_execution_failures_are_registered(self):
        contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
        self.assertEqual(
            {rule["id"] for rule in contract["render_execution_fail_closed_rules"]},
            {"TD-RENDER-REPORT-022", "TD-RENDER-EXEC-023"},
        )


if __name__ == "__main__":
    unittest.main()
