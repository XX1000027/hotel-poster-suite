#!/usr/bin/env python3
"""Regression cases for cross-module full-poster contracts."""

from __future__ import annotations

import copy
import argparse
import hashlib
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[1]
FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"
VALIDATOR = ROOT / "scripts/poster_render_validator.py"
HARNESS = ROOT / "scripts/poster_asset_harness.py"
CONTRACT = ROOT / "references/full-poster-contract.json"
CASES = [
    ("module-title-pass.html", "render-plan.json", 0),
    ("module-title-fail-style.html", "render-plan.json", 2),
    ("module-title-fail-zone1-en.html", "render-plan.json", 2),
    ("oriental-title-accent-pass.html", "oriental-title-plan.json", 0),
    ("oriental-title-accent-fail.html", "oriental-title-plan.json", 2),
    ("oriental-title-brackets-fail.html", "oriental-title-plan.json", 2),
    ("oriental-title-font-fail.html", "oriental-title-plan.json", 2),
    ("oriental-theme-token-fail.html", "oriental-title-plan.json", 2),
    ("oriental-golden-layout-b.html", "oriental-title-plan.json", 0),
    ("oriental-golden-layout-a.html", "oriental-title-plan.json", 0),
    ("oriental-full-poster-golden.html", "oriental-title-plan.json", 0),
    ("hardening-pass.html", "hardening-plan.json", 0),
    ("hardening-fail-topbar.html", "hardening-plan.json", 2),
    ("hardening-fail-zone1-size.html", "hardening-plan.json", 2),
    ("hardening-fail-opener-spacing.html", "hardening-plan.json", 2),
    ("hardening-fail-fade.html", "hardening-plan.json", 2),
]


def with_required_module_entries(html: str) -> str:
    """Keep focused render fixtures compatible with the full-poster spacing gate."""
    missing = []
    for class_name, label in (
        ("package-section", "套餐"),
        ("public-section", "公区"),
        ("rooms-section", "房型"),
        ("notice-section", "须知"),
    ):
        # Do not let a selector inside <style> masquerade as a rendered module root.
        class_values = re.findall(r"class\s*=\s*(['\"])([^'\"]*)\1", html, flags=re.IGNORECASE)
        has_rendered_class = any(class_name in value.split() for _, value in class_values)
        if not has_rendered_class:
            missing.append(f"<section class='{class_name}' style='padding-top:100px'>{label}</section>")
    if not missing:
        return html
    addition = "".join(missing)
    return html.replace("</body>", addition + "</body>") if "</body>" in html else html + addition


def gate_entry(skill: str) -> dict:
    path = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills" / skill / "references" / "gate-contract.json"
    return {
        "skill": skill,
        "path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rule_ids": [rule["id"] for rule in json.loads(path.read_text(encoding="utf-8"))["rules"]],
    }


def render_case_failure(name: str, expected: int, result: subprocess.CompletedProcess, report_path: pathlib.Path) -> str | None:
    report = {}
    if report_path.is_file():
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            report = {"failure_kind": "environment", "stage": "invalid-diagnostic-report"}
    expected_negative_rules = {
        'render gate rooms-oriental-header-fail': 'ROOMS-ORIENTAL-HEADER-008',
        'render gate zone1-landscape-style5-fail': 'ZONE1-SHARED-2L1P-004',
        'render gate shared-landscape-plus-style5-v2-overflow-fail': 'ZONE1-SHARED-2L1P-004',
        'render gate zone1-oriental-parenthetical-square-brackets-fail': 'FP-ZONE1-OPENER-009',
        'render gate zone1-oriental-s1-opener-bracket-fail': 'FP-ZONE1-OPENER-009',
        'render gate zone1-oriental-body-typography-fail': 'ZONE1-ORIENTAL-BODY-TYPOGRAPHY-018',
    }
    intended_rule = expected_negative_rules.get(name)
    if expected == 2 and intended_rule and not any(e.get('rule') == intended_rule for e in report.get('errors', [])):
        return f'{name}: intended rule {intended_rule} did not reject; report={report}'
    if result.returncode != expected:
        return f"{name}: expected {expected}, got {result.returncode}; errors={report.get('errors', [])}; failure_kind={report.get('failure_kind')}" + (f"; output={(result.stdout + result.stderr)[-1200:]}" if not report else "")
    if expected == 2 and report.get("failure_kind") != "rule-violation":
        return f"{name}: expected a rule violation but render infrastructure failed: {report} output={result.stdout}{result.stderr}"
    if expected == 0 and report.get("status") != "passed":
        return f"{name}: validator returned success without a passed report: {report}"
    return None


def oriental_fixture_root(html):
    theme = (ROOT / 'assets/oriental-theme.css').read_text()
    tokens = theme.split('.poster[data-style-variant="oriental"] {', 1)[1].split('}', 1)[0]
    html = re.sub(r'(<(?:main|div) class=[\"\'][^\"\']*\bposter\b[^\"\']*[\"\'])(?! data-style-variant)', r'\1 data-style-variant="oriental"', html, count=1)
    return html.replace('</style>', '.poster[data-style-variant="oriental"]{' + tokens + '}</style>', 1)


def bind_zone1_fixture(plan, sections, source_html, title):
    """Bind baseline fixture copy/assets before negative HTML mutations."""
    sys.path.insert(0, str(ROOT / 'scripts'))
    from poster_asset_harness import zone1_text_carriers
    asset = ROOT.parent / 'hotel-poster-zone1-narrative/assets/zone1-oriental-s1-double-landscape.html'
    plan['modules'] = [{'id': 'zone1-' + sid, 'section_id': sid, 'asset': str(asset)} for sid, _ in sections]
    clean = re.sub(r'<(?:style|script)\b[^>]*>[\s\S]*?</(?:style|script)>', '', source_html)
    copy = re.sub(r'<[^>]*>', '', clean)
    plan['_content_contract'] = {'store': {'name': title, 'address': '古城院落'},
        'zone1': {'sections': [{'id': sid, 'body': body} for sid, body in sections]},
        '_fixture': [copy, '套餐', '公区', '房型', '须知']}
    pre = plan.setdefault('preflight', {})
    pre['poster_style'] = {'id': 'oriental', **pre.get('poster_style', {})}
    pre.setdefault('zone1', {}).update({'opener_title_mode': 'single', 'opener_title': {'source': title, 'font_size_px': 44}})
    carriers, errors = zone1_text_carriers(plan, json.loads(CONTRACT.read_text()))
    if errors:
        raise AssertionError(errors)
    pre['zone1']['text_carrier_selectors'] = carriers
    return plan


def base_fixture_plan(filename, plan):
    if filename == 'oriental-full-poster-golden.html':
        html = (FIXTURES / filename).read_text()
        bind_zone1_fixture(plan, [('s1', '东方叙事正文用于验证组合后的字体、段宽与颜色不会被其他模块覆盖。')], html, '东方山居')
    return plan


def run_render_gate_cases(only_names=None) -> list[str]:
    failed = []
    svg = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='300' height='200'%3E%3C/svg%3E"
    room_style = "<style>.room__photos{width:710px}.room__header{width:710px;display:flex;align-items:center;justify-content:space-between}.room__name,.room__meta{margin:0}.room__name{font-size:32px;white-space:nowrap}.room__meta{font-size:22px}</style>"
    room_shell = lambda meta: f"<!doctype html><html><head>{room_style}</head><body><article class='room'><div class='room__header'><h3 class='room__name'>测试房型</h3><p class='room__meta'>{meta}</p></div><div class='room__photos'></div></article></body></html>"
    room_name_shell = lambda name: f"<!doctype html><html><head>{room_style}</head><body><article class='room'><div class='room__header'><h3 class='room__name'>{name}</h3><p class='room__meta'>1张2米特大床｜104m²</p></div><div class='room__photos'></div></article></body></html>"
    room_photo_shell = lambda position: f"<!doctype html><html><head><style>.room__header{{width:710px;display:flex;align-items:center;justify-content:space-between}}.room__name,.room__meta{{margin:0}}.room__name{{font-size:32px;margin:0;white-space:nowrap}}.room__meta{{font-size:22px;margin:0}}.room__main,.room__pair>div{{width:200px;height:120px;background-image:url(\"{svg}\");background-position:{position};background-size:cover}}</style></head><body><article class='room'><header class='room__header'><h3 class='room__name'>测试房型</h3><p class='room__meta'>1张2米特大床｜104m²</p></header><div class='room__main'></div><div class='room__pair'><div></div><div></div></div></article></body></html>"
    room_pair_height_shell = lambda orientation, height: f"""<!doctype html><html><head><style>
      .rooms{{display:flex;flex-direction:column;gap:60px}}.room{{display:flex;flex-direction:column;gap:20px;width:710px}}.room__header,.room__photos{{width:710px}}.room__header{{display:flex;align-items:center;justify-content:space-between}}
      .room__photos{{display:flex;flex-direction:column;gap:12px}}.room__name{{font-size:32px;margin:0;white-space:nowrap}}.room__meta{{font-size:22px;margin:0}}.room__pair{{display:flex;width:710px;height:{height}px;gap:12px}}
      .room__pair>div{{flex:1 1 0;background-image:url(\"{svg}\");background-position:center bottom;background-size:cover}}
    </style></head><body><div class='rooms'><article class='room'><header class='room__header'><h3 class='room__name'>测试房型</h3><p class='room__meta'>2张1.2米单人床｜40m²</p></header><div class='room__photos'><div class='room__pair' data-photo-orientation='{orientation}'><div></div><div></div></div></div></article></div></body></html>"""
    room_main_geometry_shell = lambda width, height: f"""<!doctype html><html><head><style>
      .rooms{{display:flex;flex-direction:column;gap:60px}}.room{{display:flex;flex-direction:column;gap:20px;width:710px}}.room__header,.room__photos{{width:710px}}.room__header{{display:flex;align-items:center;justify-content:space-between}}
      .room__name{{font-size:32px;margin:0;white-space:nowrap}}.room__meta{{font-size:22px;margin:0}}.room__main{{width:{width}px;height:{height}px;background-image:url(\"{svg}\");background-position:center bottom;background-size:cover}}
    </style></head><body><div class='rooms'><article class='room'><header class='room__header'><h3 class='room__name'>测试房型</h3><p class='room__meta'>1张1.8米大床｜40m²</p></header><div class='room__photos'><div class='room__main'></div></div></article></div></body></html>"""
    room_pair_width_shell = lambda width: room_pair_height_shell("landscape", 223).replace("width:710px;height:223px", f"width:{width}px;height:223px", 1)
    room_pair_equal_shell = lambda first_style="": room_pair_height_shell("landscape", 223).replace("<div></div><div></div>", f"<div style='{first_style}'></div><div></div>", 1)
    room_two_card_gap_shell = lambda gap: room_main_geometry_shell(710, 400).replace("gap:60px", f"gap:{gap}px", 1).replace("</article></div>", "</article><article class='room'><header class='room__header'><h3 class='room__name'>第二房型</h3><p class='room__meta'>1张1.8米大床｜40m²</p></header><div class='room__photos'><div class='room__main'></div></div></article></div>", 1)
    room_main_pair_gap_shell = lambda gap: room_pair_height_shell("landscape", 223).replace("<div class='room__pair'", f"<div class='room__main'></div><div class='room__pair'", 1).replace(".room__name{", f".room__main{{width:710px;height:400px;background-image:url(\"{svg}\");background-position:center bottom;background-size:cover}}.room__photos{{gap:{gap}px}}.room__name{{", 1)
    long_meta_style = """<style>*{box-sizing:border-box}.room__header,.room__photos{width:710px}.room__header{padding:0 40px;display:flex;align-items:center;justify-content:space-between;color:#3a3a3a}.room__name{margin:0;font-size:32px;white-space:nowrap}.room__meta{margin:0;font-size:22px;white-space:nowrap}.room__meta--split{display:grid;grid-template-columns:auto 1px auto;align-items:center;column-gap:12px;min-width:0}.room__bed-stack{display:flex;flex-direction:column;align-items:flex-end;gap:6px;text-align:right}.room__bed-stack span{display:block;white-space:nowrap}.room__meta-divider{display:block;width:1px;height:52px;background:currentColor;font-size:0;line-height:0;overflow:hidden}</style>"""
    long_meta_shell = lambda broken=False: f"""<!doctype html><html><head>{long_meta_style}</head><body><article class='room'><div class='room__header'><h3 class='room__name'>雪景浴缸大床房</h3><p class='room__meta room__meta--split' data-room-meta-layout='long-parenthetical'><span class='room__bed-stack'><span>1张2.7米特大床</span><span>{'可拆成2张1.35米双人床' if broken else '(可拆成2张1.35米双人床)'}</span></span><span class='room__meta-divider' aria-hidden='true'>｜</span><span class='room__area'>49m²</span></p></div><div class='room__photos'></div></article></body></html>"""
    long_meta_collision_shell = """<!doctype html><html><head><style>*{box-sizing:border-box}.room__header{width:520px;padding:0 20px;display:flex;align-items:center;justify-content:space-between}.room__name{font-size:32px;white-space:nowrap}.room__meta{font-size:22px;white-space:nowrap}</style></head><body><article class='room'><div class='room__header'><h3 class='room__name'>慢隅·雪景浴缸大床房</h3><p class='room__meta'>1张2.7米特大床(可拆成2张1.35米双人床)｜49m²</p></div><div class='room__photos'></div></article></body></html>"""
    def zone_shell(height, layout_padding=0, names=("餐厅",), labels=True, hidden=False):
        cells = "".join(
            f"<div class='cell'><img data-source-width='300' data-source-height='200' src=\"{svg}\">"
            + (f"<span class='label'{' hidden' if hidden else ''}>{name}</span>" if labels else "")
            + "</div>"
            for name in names
        )
        return f"<!doctype html><html><head><style>.facility-grid{{width:710px;padding:{layout_padding}px}}.facility-grid .cell{{height:{height}px;position:relative}}.facility-grid img{{width:100%;height:100%;object-fit:cover}}.facility-grid .label{{position:absolute;left:0;bottom:0;display:block;padding:4px 8px}}[data-module-title='zone2']>h2{{font-size:44px}}</style></head><body><main class='poster'><section class='zone2'><header data-module-title='zone2'><h2>公区配套</h2></header><article class='facility-grid zone2-frame' data-zone2-layout='f1'>{cells}</article></section></main></body></html>"

    def zone_plan_for(items):
        return {"_content_contract": {"zone2": {"title": "公区配套", "title_semantic_role": "module_title", "items": items}, "_fixture": ["套餐", "公区", "房型", "须知"]}, "preflight": {"module_titles": {}}, "modules": [{"id": "zone2-grid", "asset": "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-zone2-facilities/assets/f1.html"}], "skill_gate_contracts": [gate_entry("hotel-poster-zone2-facilities")]}

    zone_plan = zone_plan_for([{"id": "facility-1", "name": "餐厅", "semantic_role": "facility_item", "photo_count": 1, "render_label": True}])
    variable_names = ("餐厅", "茶室", "泳池", "书吧", "庭院")
    variable_zone_plan = zone_plan_for([{"id": f"facility-{index + 1}", "name": name, "semantic_role": "facility_item", "photo_count": 1, "render_label": True} for index, name in enumerate(variable_names)])
    group_zone_plan = zone_plan_for([{"id": "group-1", "name": "工坊、大堂", "semantic_role": "section_group", "photo_count": 5, "render_label": False}])
    zone_body_shell = lambda body: f"<!doctype html><html><head><style>.facility-grid{{width:710px}}.facility-grid .cell{{height:400px}}.facility-grid img{{width:100%;height:100%;object-fit:cover}}.zone2-copy{{width:540px;margin:28px auto 0;font:400 24px/1.6 'PingFang SC','Helvetica Neue',Arial,sans-serif;text-align:center}}[data-module-title='zone2']>h2{{font-size:44px}}</style></head><body><main class='poster'><section class='zone2' data-zone2-item-id='group-1'><header data-module-title='zone2'><h2>公区配套</h2></header><article class='facility-grid zone2-frame' data-zone2-layout='f2'><div class='cell'><img data-source-width='300' data-source-height='200' src=\"{svg}\"></div></article><p class='zone2-copy'>{body}</p></section></main></body></html>"
    zone_body_wrong_position_shell = zone_body_shell("合同正文").replace(
        "<article class='facility-grid zone2-frame'",
        "<p class='zone2-copy'>合同正文</p><article class='facility-grid zone2-frame'",
        1,
    ).replace("</article><p class='zone2-copy'>合同正文</p>", "</article>", 1)
    zone_body_plan = {"_content_contract": {"zone2": {"title": "公区配套", "title_semantic_role": "module_title", "body": "合同正文", "items": [{"id": "group-1", "name": "公区图片组", "semantic_role": "section_group", "photo_count": 1, "render_label": False}]}, "_fixture": ["套餐", "公区", "房型", "须知"]}, "preflight": {"module_titles": {}}, "modules": [{"id": "zone2-grid", "asset": "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-zone2-facilities/assets/f2.html"}], "skill_gate_contracts": [gate_entry("hotel-poster-zone2-facilities")]}
    def zone_labeled_body_shell(labels=True):
        label = "<span class='label'>餐厅</span>" if labels else ""
        return f"<!doctype html><html><head><style>.facility-grid{{width:710px}}.facility-grid .cell{{height:400px;position:relative}}.facility-grid img{{width:100%;height:100%;object-fit:cover}}.facility-grid .label{{position:absolute;left:0;right:0;bottom:0;font-size:22px;font-weight:500;white-space:nowrap}}.zone2-copy{{width:540px;margin:28px auto 0;font:400 24px/1.6 'PingFang SC','Helvetica Neue',Arial,sans-serif;text-align:center}}[data-module-title='zone2']>h2{{font-size:44px}}</style></head><body><main class='poster'><section class='zone2' data-zone2-item-id='zone2-group'><header data-module-title='zone2'><h2>公区配套</h2></header><article class='facility-grid zone2-frame zone2-label-s1-chill' data-zone2-layout='f1-s1-chill-overlay-body-below' data-zone2-label-style='s1-chill'><div class='cell'><img data-source-width='300' data-source-height='200' src=\"{svg}\">{label}</div></article><p class='zone2-copy'>合同正文</p></section></main></body></html>"
    zone_labeled_body_plan = {"_content_contract": {"zone2": {"title": "公区配套", "title_semantic_role": "module_title", "body": "合同正文", "items": [{"id": "facility-1", "name": "餐厅", "semantic_role": "facility_item", "photo_count": 1, "render_label": True}]}, "_fixture": ["套餐", "公区", "房型", "须知"]}, "preflight": {"module_titles": {}}, "modules": [{"id": "zone2-grid", "asset": "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-zone2-facilities/assets/f1-s1-chill-overlay-body-below.html"}], "skill_gate_contracts": [gate_entry("hotel-poster-zone2-facilities")]}
    section_bodies = ["餐厅正文", "设施正文", "庭院正文"]
    def zone_section_ownership_shell(bodies):
        external = lambda index, body: f"<section data-zone2-item-id='z2-{index}' data-zone2-source-group='s{index}'><article class='facility'><div class='zone2-frame' data-zone2-layout='f8'><div class='cell'><img data-source-width='300' data-source-height='200' src=\"{svg}\"></div></div></article><p class='zone2-copy'>{body}</p></section>"
        embedded = f"<section data-zone2-item-id='z2-3' data-zone2-source-group='s3'><div class='gongqu'><div class='zone2-frame grp' data-zone2-layout='style5'><div class='cell'><img data-source-width='300' data-source-height='200' src=\"{svg}\"></div><div class='right'><p class='body'>{bodies[2]}</p></div></div></div></section>"
        return f"""<!doctype html><html><head><style>
          [data-module-title='zone2']>h2{{font-size:44px}}.facility,.zone2-frame{{padding:0}}.cell{{width:300px;height:180px}}img{{width:100%;height:100%;object-fit:cover}}
          .zone2-copy,.grp .right .body{{width:540px;margin:28px auto 0;font:400 24px/1.6 'PingFang SC',sans-serif;text-align:center}}
        </style></head><body><main class='poster'><section class='zone2'><header data-module-title='zone2'><h2>公区配套</h2></header>{external(1, bodies[0])}{external(2, bodies[1])}{embedded}</section></main></body></html>"""
    zone_section_ownership_plan = {
        "_content_contract": {"zone2": {
            "title": "公区配套", "title_semantic_role": "module_title",
            "items": [
                {"id": f"z2-{index + 1}", "semantic_role": "section_group", "photo_count": 1, "render_label": False, "body": body}
                for index, body in enumerate(section_bodies)
            ],
            "sections": [
                {"id": f"z2-{index + 1}", "section_index": index + 1, "source_group": f"s{index + 1}", "photo_count": 1,
                 "required_image_paths": [f"zone2/s{index + 1}/1.jpg"], "item_refs": [f"z2-{index + 1}"], "body_ref": f"zone2.items[{index}].body"}
                for index in range(3)
            ],
        }, "_fixture": ["套餐", "公区", "房型", "须知"]},
        "preflight": {"module_titles": {}},
        "modules": [{"id": "zone2-sections", "asset": "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-zone2-facilities/assets/f8.html"}],
        "skill_gate_contracts": [gate_entry("hotel-poster-zone2-facilities")],
    }
    required_refund = "本套餐支持有效期内未预约使用随时退，过期自动退；一经预约或部分预约即视为核销，将不退不改，敬请合理安排您的出行时间(其他具体套餐预约规则详见底部购买须知)"
    notice_shell = lambda extra="", tail=None: f"<!doctype html><html><head><style>.notice-section{{padding-top:100px}}.notice-list .item{{display:flex;align-items:baseline}}.notice-list .tag{{flex-shrink:0}}</style></head><body><section class='notice-section'><header data-module-title='notice'><h2>购买须知</h2></header><div class='notice-list'><div class='item'><span class='tag'>【入住人数】</span><span class='content'>正文</span></div>{tail if tail is not None else f'''<div class='item'><span class='tag'>【退改规则】</span><span class='content'>{required_refund}</span></div>'''}</div>{extra}</section></body></html>"
    notice_plan = {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-notice")]}
    provenance_shell = lambda extra="": f"<!doctype html><html><body><main class='poster'><p>合同正文</p>{extra}</main></body></html>"
    provenance_plan = {"_content_contract": {"notice": [{"content": "合同正文"}], "_fixture": ["套餐", "公区", "房型", "须知"]}, "preflight": {"module_titles": {}}, "skill_gate_contracts": []}
    hero_shell = lambda height: f"<!doctype html><html><head><style>.hero__bg{{width:790px;height:{height}px}}</style></head><body><div class='hero__bg'></div></body></html>"
    hero_ruled_shell = lambda outer_opacity: f"""<!doctype html><html><head><style>
      .hero{{position:relative;width:790px;height:1185px}}.hero__bg{{width:790px;height:1185px}}
      .hero__frame{{position:absolute;inset:0;width:790px;height:1185px}}.hero__frame .rule-frame,.hero__frame .rule-extension{{fill:none;stroke-width:1.5}}
      .hero__frame .rule-frame{{stroke:#062D24}}.hero__frame-address{{position:absolute;top:167.75px;right:182.744px;font:400 22px/22px 'PingFang SC';color:rgb(6,45,36)}}
    </style></head><body><section class='hero'><div class='hero__bg'></div>
      <svg class='hero__frame' viewBox='0 0 790 1185'><defs>
        {''.join(f'''<linearGradient id="g{i}" gradientUnits="userSpaceOnUse"><stop stop-color="#062D24"/><stop offset="1" stop-color="#062D24" stop-opacity="{outer_opacity}"/></linearGradient>''' for i in range(4))}
      </defs><path class='rule-frame' d='M189.014 198.237H621.143V299.316H189.014Z'/>
      {''.join(f'''<path class="rule-extension" d="M187 196H147" stroke="url(#g{i})"/>''' for i in range(4))}</svg>
      <div class='hero__frame-address'>云南·丽江</div></section></body></html>"""
    hero_ruled_plan = {"preflight": {"module_titles": {}, "hero_image": {"mode": "finished-bitmap", "source_kind": "user-supplied", "source_width": 1024, "source_height": 1536, "render_width": 790, "render_height": 1185, "fit_mode": "exact"}, "hero_topbar": {"layout_id": "natural-retreat__subject-center__ruled-title-editorial"}, "hero_ruled_overlay": {"title_bbox_px": [245, 257, 805, 388]}}, "skill_gate_contracts": [gate_entry("hotel-poster-hero")]}
    zone1_shell = lambda gap, orientations: f"""<!doctype html><html><head><style>
      .gongqu img{{object-fit:cover}}.zone1-recipe{{display:flex;flex-direction:column;gap:{gap}px;width:710px}}
      .landscape-frame{{width:710px;height:380px}}.landscape-frame img{{width:100%;height:100%}}
      .grp{{display:grid;grid-template-columns:325px 369px;column-gap:16px;height:430px}}
      .grp .left img,.grp .right .photo img{{width:100%;height:100%}}
      [data-zone1-section-id='z1-a']{{margin-bottom:64px}}
    </style></head><body><section class='public-section' style='padding-top:100px'><section class='gongqu'><div class='zone1-recipe' data-zone1-recipe='landscape-plus-style5-2l1p' data-zone1-section-id='z1-a'>
      <div class='landscape-frame' data-zone1-layout='landscape-frame'><img data-photo-orientation='{orientations[0]}' src=\"{svg}\"></div>
      <div class='z1-sec' data-zone1-layout='style5-group'><div class='grp'><div class='left'><img data-photo-orientation='{orientations[1]}' src=\"{svg}\"></div><div class='right'><div class='body'>正文</div><div class='photo'><img data-photo-orientation='{orientations[2]}' src=\"{svg}\"></div></div></div></div>
    </div><div data-zone1-section-id='z1-b'><div class='body'>第二段正文</div></div></section></section></body></html>"""
    zone1_single_section_shell = lambda orientations: zone1_shell(12, orientations).replace(
        "<div data-zone1-section-id='z1-b'><div class='body'>第二段正文</div></div>", ""
    )
    zone1_plan = {"preflight": {"module_titles": {}, "zone1": {"composition": ["s1:landscape-plus-style5-2l1p"], "text_carrier_selectors": [".body"]}}, "skill_gate_contracts": [gate_entry("hotel-poster-zone1-narrative")]}
    def shared_style5_shell(height=520, overflow=False, landscape_height=230):
        body_height = 370 if overflow else 120
        landscape_rule = f"flex:0 0 {landscape_height}px" if landscape_height < 200 else f"flex:1;min-height:{landscape_height}px"
        return f"""<!doctype html><html><head><style>
          .gongqu img{{object-fit:cover}}.pa-landscape-plus-style5{{display:flex;flex-direction:column;gap:16px;width:710px}}
          .pa-landscape-plus-style5__top{{height:380px}}.pa-style5{{display:grid;grid-template-columns:325px 369px;column-gap:16px;height:{height}px}}
          .pa-style5__right{{min-width:0;min-height:0;height:100%;display:flex;flex-direction:column;overflow:visible}}.pa-style5__body{{height:{body_height}px;flex:0 0 auto}}.pa-style5__landscape{{{landscape_rule};margin-top:18px}}
        </style></head><body><section class='public-section' style='padding-top:100px'><section class='gongqu'><div data-zone1-section-id='s1' data-zone1-layout='shared-landscape-plus-style5-2l1p-v2'><div class='pa-landscape-plus-style5'>
          <div class='pa-landscape-plus-style5__top' data-photo-role='landscape'><img src=\"{svg}\"></div>
          <div class='pa-style5' data-layout-atom='style5-1p1l-embedded-copy'><div class='pa-style5__portrait' data-photo-role='portrait'><img src=\"{svg}\"></div><div class='pa-style5__right'><div class='pa-style5__body'>正文</div><div class='pa-style5__landscape' data-photo-role='landscape'><img src=\"{svg}\"></div></div></div>
        </div></div></section></section></body></html>"""
    shared_style5_plan = {"preflight": {"module_titles": {}, "zone1": {"text_carrier_selectors": [".pa-style5__body"]}}, "skill_gate_contracts": [gate_entry("hotel-poster-zone1-narrative")]}
    def oriental_zone1_shell(orientations=("landscape", "landscape"), safe_width=480, composer_shell=True):
        asset = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-zone1-narrative/assets/zone1-oriental-s1-double-landscape.html"
        html = asset.read_text(encoding="utf-8").replace("max-width:480px", f"max-width:{safe_width}px")
        if composer_shell:
            html = html.replace(
                '<main class="demo">',
                '<section class="public-section" style="padding-top:100px"><main class="demo poster gongqu">',
                1,
            ).replace('</main></body>', '</main></section></body>', 1)
        if len(orientations) == 1:
            html = re.sub(r'\s*<div class="photo photo--bottom"[^>]*>.*?</div>', "", html, count=1, flags=re.DOTALL)
        elif orientations[1] != "landscape":
            marker = 'data-photo-orientation="landscape"'
            head, tail = html.rsplit(marker, 1)
            html = head + f'data-photo-orientation="{orientations[1]}"' + tail
        return oriental_fixture_root(html)
    def oriental_zone1_parenthetical(keep_decorative_brackets=False):
        html = oriental_zone1_shell().replace(
            'data-opener-title-source="瑶里古镇" data-oriental-title>瑶里古镇',
            'data-opener-title-source="听花堂(丽江南轩店)" data-oriental-title>听花堂<br>(丽江南轩店)',
        ).replace('data-opener-title-mode="single"', 'data-opener-title-mode="semantic-two-line"')
        if not keep_decorative_brackets:
            html = html.replace(' data-oriental-title>听花堂<br>', '>听花堂<br>')
        return html.replace('</style>', '.opener__name{line-height:1.2}</style>')
    oriental_zone1_plan = {"preflight": {"module_titles": {}, "zone1": {"composition": ["s1:oriental-s1-double-landscape"], "text_carrier_selectors": [".opener__name", ".side__title", "[data-style-word]", ".section-copy__title", ".section-copy__body"]}}, "skill_gate_contracts": [gate_entry("hotel-poster-zone1-narrative")]}
    bind_zone1_fixture(oriental_zone1_plan,
        [('s1', '此处展示东方风格的叙事文段排版，正式生成时必须替换为线框中的原始文案。')],
        oriental_zone1_shell(), '瑶里古镇')
    oriental_zone1_plan['integrity_contract'] = {'module_copy_contract': {'zone1': {
        'source_literals': oriental_zone1_plan['_content_contract']['_fixture'] + ['古城院落'],
        'structural_literals': [], 'semantic_side_labels': [
            {'section_id': 's1', 'side': 'left', 'text': '古城', 'source_quote': '古城', 'reason': 'fixture location'},
            {'section_id': 's1', 'side': 'right', 'text': '院落', 'source_quote': '院落', 'reason': 'fixture setting'}]}}}
    parenthetical_plan = copy.deepcopy(oriental_zone1_plan)
    parenthetical_plan['preflight']['zone1'].update({'opener_title_mode': 'semantic-two-line',
        'opener_title': {'source': '听花堂(丽江南轩店)', 'font_size_px': 44}})
    parenthetical_plan['_content_contract']['store']['name'] = '听花堂(丽江南轩店)'
    opener_content_plan = copy.deepcopy(oriental_zone1_plan)
    opener_content_plan["preflight"]["zone1"].update({
        "opener_title_mode": "single",
        "opener_title": {"source": "瑶里古镇", "font_size_px": 44},
    })
    single_store_title_shell = (FIXTURES / "module-title-pass.html").read_text(encoding="utf-8")
    single_store_title_plan = json.loads((FIXTURES / "render-plan.json").read_text(encoding="utf-8"))
    public_style_e_shell = lambda pair_gap, body_width, text_align="center": f"""<!doctype html><html><head><style>
      .pub__feature--v1.pub__feature--with-bottom-photo .pub__feature__pair{{margin-bottom:{pair_gap}px}}
      .pub__feature--with-bottom-photo .pub__feature__bottom-photo{{margin-bottom:24px}}
      .pub__feature__caption.pub__feature__caption--body-only{{display:flex;justify-content:center}}
      .pub__feature__caption--body-only .body{{flex:0 1 540px;max-width:{body_width}px;text-align:{text_align}}}
    </style></head><body>
      <h2 data-opener-title-mode='single' style='font-size:44px;font-weight:700'>测试民宿</h2>
      <p class='heading__addr' style='font-size:24px'>测试地址</p>
      <section class='pub__feature pub__feature--v1 pub__feature--with-bottom-photo'>
        <div class='pub__feature__pair'></div>
        <div class='pub__feature__bottom-photo'></div>
        <div class='pub__feature__caption pub__feature__caption--body-only'><p class='body'>测试正文</p></div>
      </section>
    </body></html>"""
    public_plan = {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-public-area")]}
    package_l_rule_shell = lambda source_attr=True, direction="column": f"""<!doctype html><html><head><style>
      .rule__value--semicolon-lines{{display:flex;flex-direction:{direction}}}
    </style></head><body>
      <div class='benefits'><span class='benefit__tag'{" data-benefit-source-tag='赠'" if source_attr else ""}>[赠]</span></div>
      <div class='rule rule--stack'><span class='rule__value rule__value--semicolon-lines'>
        <span class='rule__line'>第一段；</span><span class='rule__line'>第二段；</span>
      </span></div>
    </body></html>"""
    package_plan = {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-package")]}
    package_b_plan = copy.deepcopy(package_plan)
    package_b_plan["modules"] = [{"id": "package-b", "package_group": "b-test", "package_family": {"layout": "B", "variant": "default"}}]
    package_overflow_plan = {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-package")]}
    package_overflow_shell = lambda width: f"""<!doctype html><html><head><style>*{{box-sizing:border-box}}.family{{width:300px}}.role{{width:300px;height:60px;overflow:visible}}.copy{{display:block;width:{width}px;height:30px}}</style></head><body><section class='family' data-package-group='pkg-1'><div class='role' data-package-role='price-room'><span class='copy'>测试套餐长文案</span></div><div class='role' data-package-role='benefits'>权益</div><div class='role' data-package-role='rules'>规则</div></section></body></html>"""
    package_width_shell = lambda benefit_width: f"""<!doctype html><html><head><style>*{{box-sizing:border-box}}.family{{width:790px}}.price{{width:710px;height:80px;margin:0 auto}}.combined{{width:{benefit_width}px;height:100px;margin:20px auto 0}}</style></head><body><section class='family package-section' style='padding-top:100px' data-package-group='pkg-1'><div class='price' data-package-role='price-room'>价格房型</div><div class='combined'><div data-package-role='benefits'>权益</div><div data-package-role='rules'>规则</div></div></section></body></html>"""
    def package_b_room_shell(row_height=101, tokenized=True):
        room_copy = "<span class='room-token'>云蓝大床/</span><span class='room-token'>云瑟亲子/</span><span class='room-token'>奢·观云浴缸露台大床房</span>" if tokenized else "云蓝大床/云瑟亲子/奢·观云浴缸露台大床房"
        return f"""<!doctype html><html><head><style>
          *{{box-sizing:border-box}}[data-layout='B']{{width:710px}}.row{{display:flex}}.cell--room{{width:356px;height:{row_height}px;padding:0 18px;display:flex;align-items:center;justify-content:center}}
          .cell--room p{{width:320px;margin:0;display:flex;flex-wrap:wrap;justify-content:center;font:400 24px/1.4 'PingFang SC',sans-serif}}.room-token{{white-space:nowrap}}
          .oriental-price{{display:flex;gap:8px}}.oriental-price__stay,.oriental-price__unit{{font-size:30px;line-height:30px}}.oriental-price__number{{font-size:40px;line-height:36px}}
        </style></head><body><section data-package-group='b-test' data-layout='B'><div data-package-role='price-room'><p class='oriental-price'><span class='oriental-price__stay'>2晚</span><span class='oriental-price__number'>2798</span><span class='oriental-price__unit'>元起</span></p><div class='row'><div class='cell--room'><p>{room_copy}</p></div></div></div><div data-package-role='benefits'>权益</div><div data-package-role='rules'>规则</div></section></body></html>"""
    default_body_font_shell = lambda family: f"""<!doctype html><html><head><style>.pa-style5__body{{font:400 24px/1.6 '{family}',sans-serif}}</style></head><body><main class='poster'><p class='pa-style5__body'>通用正文</p></main></body></html>"""
    default_body_font_plan = {"preflight": {"module_titles": {}, "poster_style": {"id": "default"}}, "skill_gate_contracts": []}
    oriental_header_path = "M14 12C14 5.3726 19.3726 0 26 0H680C687.732 0 694 6.268 694 14C702.837 14 710 21.1634 710 30V74H0V26C0 18.268 6.268 12 14 12Z"
    def oriental_shell(layout_class="layout-b", header_path=oriental_header_path, body_font="PingFang SC", include_root=True):
        root_attr = " data-package-style='oriental'" if include_root else ""
        return f"""<!doctype html><html><head><style>
          .sky{{font-family:'Sky Heart Clear Serif SC','Songti SC',serif}}
          .ping{{font-family:'{body_font}',sans-serif}}
        </style></head><body><section class='{layout_class}' data-package-group='synthetic' data-layout='B'{root_attr}>
          <header class='sky' data-oriental-role='header'><svg><path d='{header_path}'/></svg></header>
          <div class='sky' data-oriental-role='price-room-copy'>测试房型</div>
          <div class='sky' data-oriental-role='benefit-tag'><span>食</span><svg aria-hidden='true'></svg></div>
          <div class='ping' data-oriental-role='benefit-body'>双人早餐</div>
          <span class='sky' data-oriental-role='rule-key'>使用日期：</span>
          <span class='ping' data-oriental-role='rule-body'>即日起</span>
        </section></body></html>"""
    def oriental_component_shell(width=710, price_columns=1):
        prices = ''.join(f"<span class='price'>价格{index + 1}</span>" for index in range(price_columns))
        component = "file:///__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/oriental-package-header-component.css"
        return f"""<!doctype html><html><head><link rel='stylesheet' href='{component}'><style>
          .root{{width:{width}px}}.head{{position:relative;width:{width}px;height:74px;display:grid;grid-template-columns:repeat({price_columns},1fr)}}
          .price{{position:relative;color:#fff}}
          .sky{{font-family:'Sky Heart Clear Serif SC','Songti SC',serif}}.ping{{font-family:'PingFang SC',sans-serif}}
        </style></head><body><section class='root' data-package-group='synthetic' data-layout='B' data-package-style='oriental'>
          <header class='head' data-oriental-role='header'><span class='oriental-header-shape' data-oriental-header-component='canonical-mask-v1'></span>{prices}</header>
          <div class='sky' data-oriental-role='price-room-copy'>测试房型</div>
          <div class='sky' data-oriental-role='benefit-tag'><span>食</span><svg></svg></div><div class='ping' data-oriental-role='benefit-body'>早餐</div>
          <span class='sky' data-oriental-role='rule-key'>日期：</span><span class='ping' data-oriental-role='rule-body'>即日起</span>
        </section></body></html>"""
    oriental_synthetic_plan = {
        "preflight": {
            "module_titles": {},
            "poster_style": {"id": "oriental"},
            "package_style": {
                "id": "oriental",
                "minimum_role_counts": {
                    "header": 1,
                    "price-room-copy": 1,
                    "benefit-tag": 1,
                    "benefit-body": 1,
                    "rule-key": 1,
                    "rule-body": 1,
                },
            },
        },
        "modules": [{"id": "package-main", "package_group": "synthetic", "package_family": {"layout": "B", "variant": "oriental"}, "asset": "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/oriental/package-B-oriental.html"}],
        "skill_gate_contracts": [gate_entry("hotel-poster-package")],
    }
    package_a_shell = lambda rendered_state, breathing, left_head="价格": f"<!doctype html><html><head><style>.package-section{{padding-top:100px}}.card__head,.card__row{{display:grid;grid-template-columns:42% 58%}}.combined-block{{padding:32px 40px {34 if breathing else 0}px}}</style></head><body><section class='package-section'><div class='card'><div class='card__head'><div>{left_head}</div><div>房型</div></div><div class='card__row'><div class='card__col'>价格内容</div><div class='card__col'>房型内容</div></div></div><section class='combined-block' data-package-state='{rendered_state}'>权益</section></section></body></html>"
    def package_a_plan(state, authorization=None):
        decision = {"package_group": "pkg-1", "state": state}
        if authorization is not None:
            decision["edge_authorization"] = authorization
        return {"preflight": {"module_titles": {}, "package_states": [decision]}, "modules": [{"id": "package-main", "asset": "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/package-A-yuemushan.html", "package_group": "pkg-1"}], "skill_gate_contracts": [gate_entry("hotel-poster-package")]}
    module_boundary_shell = lambda rooms_tail: f"""<!doctype html><html><head><style>
      *{{box-sizing:border-box}}body{{margin:0}}
      .package-section,.public-section,.rooms-section,.notice-section{{padding-top:100px}}
      .hero>div,.pkg-tail>div,.public-tail>div,.rooms-tail>div{{height:50px}}
      .package-section>div,.public-section>div,.rooms-section>div,.notice-section>div{{height:20px}}
      .rooms-tail{{padding-bottom:{rooms_tail}px}}
    </style></head><body>
      <section class='hero'><div>Hero</div></section>
      <section class='package-section'><div>套餐入口</div></section>
      <section class='pkg-tail'><div>套餐末块</div></section>
      <section class='public-section'><div>公区入口</div></section>
      <section class='public-tail'><div>公区末块</div></section>
      <section class='rooms-section'><div>房型入口</div></section>
      <section class='rooms-tail'><div>房型末块</div></section>
      <section class='notice-section'><div>须知入口</div></section>
    </body></html>"""
    module_boundary_plan = {
        "preflight": {
            "module_titles": {},
            "module_boundary_validation": {"enabled": True, "target_gap_px": 100},
        },
        "skill_gate_contracts": [],
    }
    oriental_rooms_asset = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-rooms/assets/oriental/rooms-reference.html"
    oriental_theme = (pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-full-poster/assets/oriental-theme.css").read_text(encoding="utf-8")
    oriental_title_accent = (pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-full-poster/assets/oriental-module-title-accent.css").read_text(encoding="utf-8")
    oriental_rooms_shell = oriental_rooms_asset.read_text(encoding="utf-8")
    oriental_rooms_shell = oriental_rooms_shell.replace(
        '<link rel="stylesheet" href="../../../hotel-poster-full-poster/assets/oriental-theme.css">',
        f"<style>{oriental_theme}</style>",
        1,
    ).replace(
        '<link rel="stylesheet" href="../../../hotel-poster-full-poster/assets/oriental-module-title-accent.css">',
        f"<style>{oriental_title_accent}</style>",
        1,
    )
    oriental_rooms_shell = oriental_rooms_shell.replace('<article>', '<article class="room">').replace('</style>', '.room__name{white-space:nowrap}</style>')
    oriental_rooms_plan = {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}
    oriental_package_b_asset = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/assets/oriental/package-B-oriental.html"
    oriental_package_header_css = (pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/assets/oriental/components/oriental-package-header-component.css").read_text(encoding="utf-8")
    oriental_package_b_shell = oriental_package_b_asset.read_text(encoding="utf-8").replace(
        '<link rel="stylesheet" href="components/oriental-package-header-component.css">',
        f"<style>{oriental_package_header_css}</style>",
        1,
    )
    oriental_package_b_shell = oriental_fixture_root(oriental_package_b_shell.replace(
        '<main class="demo-shell">', '<main class="demo-shell poster"><section class="package-section" style="padding-top:100px">'
    ).replace('</main>', '</section></main>'))
    # Audit the real asset under the canonical poster palette (including when :root is stripped).
    b_theme_css = (pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-full-poster/assets/oriental-theme.css").read_text(encoding="utf-8")
    b_theme_tokens = b_theme_css.split('.poster[data-style-variant="oriental"] {', 1)[1].split('}', 1)[0]
    b_theme_shell = re.sub(r":root\s*\{[^}]*\}", "", oriental_package_b_shell, count=1).replace(
        "</head>", "<style>body{" + b_theme_tokens + "}</style></head>")
    b_inherited_shell = b_theme_shell.replace("--oriental-paper:#f5f1ed;", "").replace("--oriental-paper-alt:#e9e1dc;", "")
    oriental_plan = copy.deepcopy(oriental_synthetic_plan)
    oriental_plan["modules"][0]["package_group"] = "asset-demo"
    oriental_plan["modules"][0]["package_family"] = {"layout": "B", "variant": "oriental"}
    oriental_plan["preflight"]["package_style"]["minimum_role_counts"] = {
        "header": 1, "price-room-copy": 5, "benefit-tag": 2,
        "benefit-body": 2, "rule-key": 2, "rule-body": 2,
    }
    oriental_body_plan = copy.deepcopy(zone_body_plan)
    oriental_body_plan['preflight']['poster_style'] = {'id': 'oriental'}
    oriental_body_plan['_content_contract']['zone2']['items'][0]['body'] = '合同正文'
    oriental_zone2_body_shell = zone_body_shell('合同正文').replace("'PingFang SC','Helvetica Neue',Arial,sans-serif", "'Sky Heart Clear Serif SC',serif").replace('</style>', '.zone2-copy{color:#5d453e}</style>')
    oriental_zone2_body_shell = oriental_fixture_root(oriental_zone2_body_shell.replace(
        " data-zone2-item-id='group-1'", "").replace("</header>", "</header><div data-zone2-item-id='group-1'>", 1).replace("</section>", "</div></section>", 1))
    oriental_zone2_body_shell = oriental_zone2_body_shell.replace("<article class='facility-grid", "<div class='facility'><article class='facility-grid", 1).replace('</article><p', '</article></div><p', 1)
    oriental_coverage_shell = """<!doctype html><html><head><style>
      *{box-sizing:border-box}.poster{width:790px;--oriental-ink:#25150a;--oriental-heading:#5d453e;--oriental-body:#88716a;--oriental-accent:#ff7f35;--oriental-line:#946d59;--oriental-paper:#e8e0d9;--oriental-paper-alt:#e9e1dc}
      .package-section,.public-section,.rooms-section,.notice-section{padding-top:100px}.oriental-package{width:710px}.oriental-copy,.section-copy__body,.body-center-540,.zone2-copy{width:540px;font:400 24px/1.6 'Sky Heart Clear Serif SC',serif;color:rgb(93,69,62)}
      .room,.oriental-room{width:710px}.oriental-room__header,.room__photos{width:710px}.oriental-room__header{height:72px;background:#25150a}.notice-list .tag{color:rgb(136,113,106)}.notice-list .content{color:rgb(93,69,62)}
    </style></head><body><main class='poster' data-style-variant='oriental' data-oriental-notice-asset='reference-v1'>
      <section class='package-section'><div class='oriental-package' data-package-group='pkg-1'><span data-oriental-role='price-room-copy'>房型</span><span data-oriental-role='benefit-body'>权益</span><span data-oriental-role='rule-body'>规则</span></div></section>
      <section class='public-section'><h1 class='opener__name' data-opener-content-model='canonical-text-v1' data-opener-title-mode='single' data-opener-title-source='东方测试酒店' data-oriental-title>东方测试酒店</h1><div data-zone1-section-id='z1-1'><div class='section-copy'><p class='section-copy__body'>第一段</p></div></div><div data-zone1-section-id='z1-2'><div class='section-copy'><p class='section-copy__body body-center-540'>第二段</p></div></div></section>
      <section class='zone2'><div data-zone2-item-id='z2-1'><p class='zone2-copy'>设施正文</p></div></section>
      <section class='rooms-section'><div class='rooms'><article class='room'><header class='room__header oriental-room__header'>测试房型</header><div class='room__photos'>图片区</div></article></div></section>
      <section class='notice-section'><div class='notice-list'><span class='tag'>标签</span><span class='content'>正文</span></div></section>
    </main></body></html>"""
    oriental_coverage_plan = {"preflight": {"module_titles": {}, "poster_style": {"id": "oriental"}}, "skill_gate_contracts": []}
    oriental_coverage_shell = oriental_coverage_shell.replace('</style>', ".opener__name{width:710px;margin:0 auto;font:700 44px/1 'Songti SC';white-space:nowrap;text-align:center}.opener__name::before{content:'['}.opener__name::after{content:']'}</style>")
    bind_zone1_fixture(oriental_coverage_plan, [('z1-1', '第一段'), ('z1-2', '第二段')], oriental_coverage_shell, '东方测试酒店')
    cases = [
        ("rooms-meta-pass", room_shell("1张2米特大床｜104m²"), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 0),
        ("rooms-meta-fail-order", room_shell("104m²｜1张2米特大床"), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-bottom-align-pass", room_photo_shell("center bottom"), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 0),
        ("rooms-bottom-align-fail", room_photo_shell("center center"), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-pair-landscape-height-pass", room_pair_height_shell("landscape", 223), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 0),
        ("rooms-pair-landscape-height-fail", room_pair_height_shell("landscape", 260), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-pair-portrait-orientation-fail", room_pair_height_shell("portrait", 460), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-main-geometry-pass", room_main_geometry_shell(710, 400), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 0),
        ("rooms-main-geometry-fail", room_main_geometry_shell(690, 380), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-pair-width-pass", room_pair_width_shell(710), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 0),
        ("rooms-pair-width-fail", room_pair_width_shell(680), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-pair-equal-width-pass", room_pair_equal_shell(), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 0),
        ("rooms-pair-equal-width-fail", room_pair_equal_shell("flex:0 0 300px"), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-card-gap-pass", room_two_card_gap_shell(60), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 0),
        ("rooms-card-gap-fail", room_two_card_gap_shell(40), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-header-photo-gap-pass", room_pair_height_shell("landscape", 223), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 0),
        ("rooms-header-photo-gap-fail", room_pair_height_shell("landscape", 223).replace("gap:20px", "gap:30px", 1), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-main-pair-gap-pass", room_main_pair_gap_shell(12), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 0),
        ("rooms-main-pair-gap-fail", room_main_pair_gap_shell(20), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-pair-inner-gap-fail", room_pair_height_shell("landscape", 223).replace("height:223px;gap:12px", "height:223px;gap:20px", 1), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-header-computed-layout-fail", room_pair_height_shell("landscape", 223).replace("align-items:center", "align-items:flex-start", 1), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-meta-computed-size-fail", room_pair_height_shell("landscape", 223).replace(".room__meta{font-size:22px;margin:0}", ".room__meta{font-size:20px;margin:0}", 1), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-name-parens-pass", room_name_shell("云栖大床房(露台)"), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 0),
        ("rooms-name-parens-fail", room_name_shell("云栖大床房（露台）"), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-oriental-header-pass", oriental_rooms_shell, oriental_rooms_plan, 0),
        ("rooms-oriental-header-fail", oriental_rooms_shell.replace("height:72px", "height:70px", 1), oriental_rooms_plan, 2),
        ("rooms-header-photo-align-pass", oriental_rooms_shell, oriental_rooms_plan, 0),
        ("rooms-header-photo-align-fail", oriental_rooms_shell.replace(".room__photos{width:710px", ".room__photos{margin-left:10px;width:710px", 1), oriental_rooms_plan, 2),
        ("rooms-long-meta-pass", long_meta_shell(), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 0),
        ("rooms-long-meta-collision-fail", long_meta_collision_shell, {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("rooms-long-meta-structure-fail", long_meta_shell(True), {"preflight": {"module_titles": {}}, "skill_gate_contracts": [gate_entry("hotel-poster-rooms")]}, 2),
        ("zone2-crop-pass", zone_shell(400), zone_plan, 0),
        ("zone2-crop-fail", zone_shell(320), zone_plan, 2),
        ("zone2-unplanned-copy-fail", zone_shell(400).replace("</section>", "<p class='zone2-copy'>自创正文</p></section>"), zone_plan, 2),
        ("zone2-body-contract-pass", zone_body_shell("合同正文"), zone_body_plan, 0),
        ("zone2-body-contract-fail", zone_body_shell("擅自改写"), zone_body_plan, 2),
        ("zone2-body-position-fail", zone_body_wrong_position_shell, zone_body_plan, 2),
        ("zone2-labeled-body-contract-pass", zone_labeled_body_shell(True), zone_labeled_body_plan, 0),
        ("zone2-labeled-body-missing-label-fail", zone_labeled_body_shell(False), zone_labeled_body_plan, 2),
        ("zone2-section-copy-ownership-layout-aware-pass", zone_section_ownership_shell(section_bodies), zone_section_ownership_plan, 0),
        ("zone2-section-copy-ownership-swapped-fail", zone_section_ownership_shell([section_bodies[1], section_bodies[0], section_bodies[2]]), zone_section_ownership_plan, 2),
        ("zone2-layout-padding-pass", zone_shell(400, 0), zone_plan, 0),
        ("zone2-layout-padding-fail", zone_shell(400, 24), zone_plan, 2),
        ("zone2-layout-marker-fail", zone_shell(400).replace(" data-zone2-layout='f1'", ""), zone_plan, 2),
        ("zone2-variable-facility-labels-pass", zone_shell(400, names=variable_names), variable_zone_plan, 0),
        ("zone2-group-grid-no-labels-pass", zone_shell(400, names=variable_names, labels=False), group_zone_plan, 0),
        ("zone2-group-grid-hidden-label-fail", zone_shell(400, names=variable_names, hidden=True), group_zone_plan, 2),
        ("zone2-distinct-facility-missing-label-fail", zone_shell(400, names=variable_names, labels=False), variable_zone_plan, 2),
        ("package-a-breathing-pass", package_a_shell("breathing", True), package_a_plan("breathing"), 0),
        ("package-a-edge-unauthorized-fail", package_a_shell("edge", False), package_a_plan("edge"), 2),
        ("package-a-edge-authorized-pass", package_a_shell("edge", False), package_a_plan("edge", {"source": "user-current-turn", "quote": "权益区底部不要留白"}), 0),
        ("package-a-state-mismatch-fail", package_a_shell("edge", False), package_a_plan("breathing"), 2),
        ("package-a-header-structure-fail", package_a_shell("breathing", True, "1晚"), package_a_plan("breathing"), 2),
        ("package-oriental-layout-b-pass", oriental_package_b_shell, oriental_plan, 0),
        ("package-oriental-other-layout-pass", oriental_shell("layout-e-tier"), oriental_synthetic_plan, 0),
        ("package-oriental-content-increment-pass", oriental_shell("layout-e-tier").replace("</section>", "<div class='sky' data-oriental-role='price-room-copy'>新增套餐</div><span class='ping' data-oriental-role='rule-body'>新增规则</span></section>"), oriental_synthetic_plan, 0),
        ("package-oriental-minimum-role-fail", oriental_shell("layout-e-tier").replace("data-oriental-role='rule-body'", "data-oriental-role='removed-rule-body'"), oriental_synthetic_plan, 2),
        ("package-oriental-narrow-single-header-pass", oriental_component_shell(360, 1), oriental_synthetic_plan, 0),
        ("package-oriental-wide-three-column-header-pass", oriental_component_shell(710, 3), oriental_synthetic_plan, 0),
        ("package-oriental-root-missing-fail", oriental_shell(include_root=False), oriental_synthetic_plan, 2),
        ("package-oriental-header-path-fail", oriental_shell(header_path="M0 0H710V74H0Z"), oriental_synthetic_plan, 2),
        ("package-oriental-benefit-font-fail", oriental_shell(body_font="Sky Heart Clear Serif SC"), oriental_synthetic_plan, 2),
        ("package-oriental-cell-padding-pass", oriental_package_b_shell, oriental_plan, 0),
        ("package-oriental-cell-padding-fail", oriental_package_b_shell.replace("padding-left:20px", "padding-left:8px", 1), oriental_plan, 2),
        ("package-b-asset-fill-pass", oriental_package_b_shell, oriental_plan, 0),
        ("package-b-asset-fill-theme-pass", b_theme_shell, oriental_plan, 0),
        ("package-b-asset-fill-theme-inherited-fail", b_inherited_shell, oriental_plan, 2),
        ("package-b-asset-fill-gradient-missing-fail", b_theme_shell.replace("linear-gradient(180deg,#f4efea 0%,rgba(244,239,234,0) 100%)", "none"), oriental_plan, 2),
        ("package-b-asset-fill-gradient-solid-fail", b_theme_shell.replace("rgba(244,239,234,0) 100%", "rgb(244,239,234) 100%"), oriental_plan, 2),
        ("package-b-asset-fill-fail", oriental_package_b_shell.replace("#f5f1ed", "#ffffff"), oriental_plan, 2),
        ("notice-structure-pass", notice_shell(), notice_plan, 0),
        ("notice-footer-mark-fail", notice_shell("<div class='footer-mark'>UNPLANNED FOOTER</div>"), notice_plan, 2),
        ("notice-refund-tail-pass", notice_shell(), notice_plan, 0),
        ("notice-refund-tail-missing-fail", notice_shell(tail=""), notice_plan, 2),
        ("notice-refund-tail-not-last-fail", notice_shell(tail=f"<div class='item'><span class='tag'>【退改规则】</span><span class='content'>{required_refund}</span></div><div class='item'><span class='tag'>【其他规则】</span><span class='content'>正文</span></div>"), notice_plan, 2),
        ("content-provenance-pass", provenance_shell(), provenance_plan, 0),
        ("content-provenance-extra-copy-fail", provenance_shell("<p>UNPLANNED FOOTER</p>"), provenance_plan, 2),
        ("hero-fit-pass", hero_shell(1185), {"preflight": {"module_titles": {}, "hero_image": {"mode": "finished-bitmap", "source_kind": "user-supplied", "source_width": 1024, "source_height": 1536, "render_width": 790, "render_height": 1185, "fit_mode": "exact"}}, "skill_gate_contracts": [gate_entry("hotel-poster-hero")]}, 0),
        ("hero-fit-fail", hero_shell(1086), {"preflight": {"module_titles": {}, "hero_image": {"mode": "finished-bitmap", "source_kind": "user-supplied", "source_width": 1024, "source_height": 1536, "render_width": 790, "render_height": 1086, "fit_mode": "exact"}}, "skill_gate_contracts": [gate_entry("hotel-poster-hero")]}, 2),
        ("hero-ruled-overlay-pass", hero_ruled_shell(0), hero_ruled_plan, 0),
        ("hero-ruled-overlay-fail", hero_ruled_shell(.5), hero_ruled_plan, 2),
        ("hero-ruled-overlay-geometry-fail", hero_ruled_shell(0).replace("M189.014 198.237H621.143V299.316H189.014Z", "M170 180H640V320H170Z"), hero_ruled_plan, 2),
        ("zone1-landscape-style5-pass", shared_style5_shell(), shared_style5_plan, 0),
        ("shared-landscape-plus-style5-v2-pass", shared_style5_shell(), shared_style5_plan, 0),
        ("shared-landscape-plus-style5-v2-tall-pass", shared_style5_shell(620), shared_style5_plan, 0),
        ("shared-landscape-plus-style5-v2-image-height-fail", shared_style5_shell(520, False, 180), shared_style5_plan, 2),
        ("shared-landscape-plus-style5-v2-overflow-fail", shared_style5_shell(520, True), shared_style5_plan, 2),
        ("zone1-adjacent-layout-rhythm-pass", zone1_shell(12, ["landscape", "portrait", "landscape"]), zone1_plan, 0),
        ("zone1-adjacent-layout-rhythm-fail", zone1_shell(12, ["landscape", "portrait", "landscape"]).replace("data-zone1-layout='style5-group'", "data-zone1-layout='landscape-frame'"), zone1_plan, 2),
        ("zone1-single-section-spacing-pass", zone1_single_section_shell(["landscape", "portrait", "landscape"]), zone1_plan, 0),
        ("zone1-landscape-style5-fail", shared_style5_shell().replace("data-photo-role='landscape'", "data-photo-role='portrait'", 1), shared_style5_plan, 2),
        ("zone1-section-spacing-fail", zone1_shell(12, ["landscape", "portrait", "landscape"]).replace("margin-bottom:64px", "margin-bottom:128px"), zone1_plan, 2),
        ("zone1-invented-title-fail", zone1_shell(12, ["landscape", "portrait", "landscape"]).replace("<div class='body'>第二段正文</div>", "<h3 class='story-title'>自创标题</h3><div class='body'>第二段正文</div>"), zone1_plan, 2),
        ("zone1-hidden-contract-copy-fail", zone1_shell(12, ["landscape", "portrait", "landscape"]).replace("<div class='body'>第二段正文</div>", "<div class='body'><span style='display:none'>隐藏标题</span>第二段正文</div>"), zone1_plan, 2),
        ("zone1-oriental-s1-pass", oriental_zone1_shell(), oriental_zone1_plan, 0),
        ("zone1-opener-content-model-pass", oriental_zone1_shell(), opener_content_plan, 0),
        ("zone1-opener-content-model-fail", oriental_zone1_shell().replace(">瑶里古镇</h1>", ">瑶里古镇<span aria-hidden='true' style='display:inline-block;width:28px'></span></h1>", 1), opener_content_plan, 2),
        ("single-store-title-font-pass.html", single_store_title_shell, single_store_title_plan, 0),
        ("single-store-title-font-fail.html", single_store_title_shell.replace('"Songti SC",serif', '"FliggyFont",sans-serif'), single_store_title_plan, 2),
        ("zone1-oriental-composer-shell-fail", oriental_zone1_shell(composer_shell=False), oriental_zone1_plan, 2),
        ("zone1-oriental-parenthetical-no-square-brackets-pass", oriental_zone1_parenthetical(), parenthetical_plan, 0),
        ("zone1-oriental-parenthetical-square-brackets-fail", oriental_zone1_parenthetical(True), parenthetical_plan, 2),
        ("zone1-oriental-s1-count-fail", oriental_zone1_shell(("landscape",)), oriental_zone1_plan, 2),
        ("zone1-oriental-s1-orientation-fail", oriental_zone1_shell(("landscape", "portrait")), oriental_zone1_plan, 2),
        ("zone1-oriental-s1-word-width-fail", oriental_zone1_shell(safe_width=540), oriental_zone1_plan, 2),
        ("zone1-oriental-s1-photo-geometry-fail", oriental_zone1_shell().replace("height:287px", "height:280px"), oriental_zone1_plan, 2),
        ("zone1-oriental-s1-word-opacity-fail", oriental_zone1_shell().replace("opacity:.4", "opacity:.7"), oriental_zone1_plan, 2),
        ("zone1-oriental-s1-side-dot-fail", oriental_zone1_shell().replace('<i class="side__dot"></i>', "", 1), oriental_zone1_plan, 2),
        ("zone1-oriental-s1-opener-bracket-fail", oriental_zone1_shell().replace('content:"["', 'content:""'), oriental_zone1_plan, 2),
        ("zone1-oriental-s1-body-font-fail", oriental_zone1_shell().replace('font:400 24px/1.6 "Sky Heart Clear Serif SC","Sky_Heart_Clear_Serif_SC","STSong",serif;', 'font:400 24px/1.6 "PingFang SC",sans-serif;'), oriental_zone1_plan, 2),
        ("zone1-oriental-s1-copy-gap-fail", oriental_zone1_shell().replace("gap:16px", "gap:20px"), oriental_zone1_plan, 2),
        ("zone1-oriental-side-copy-pass", oriental_zone1_shell(), oriental_zone1_plan, 0),
        ("zone1-oriental-side-copy-fail", oriental_zone1_shell().replace("古<br>城", "古<br>城<br>里", 1), oriental_zone1_plan, 2),
        ("zone1-oriental-body-typography-pass", oriental_zone1_shell(), oriental_zone1_plan, 0),
        ("zone1-oriental-body-typography-fail", oriental_zone1_shell().replace("width:540px;margin:26px auto 0;text-align:center;color:#5d453e", "width:540px;margin:26px auto 0;text-align:center;color:#88716a", 1), oriental_zone1_plan, 2),
        ("zone2-oriental-body-typography-pass", oriental_zone2_body_shell, oriental_body_plan, 0),
        ("zone2-oriental-body-typography-fail", oriental_zone2_body_shell.replace("24px/1.6", "22px/1.6"), oriental_body_plan, 2),
        ("oriental-module-coverage-pass", oriental_coverage_shell, oriental_coverage_plan, 0),
        ("oriental-module-coverage-section-fail", oriental_coverage_shell.replace("class='section-copy__body body-center-540'", "class='section-copy__body body-center-540' style='font-family:PingFang SC'", 1), oriental_coverage_plan, 2),
        ("public-style-e-extension-pass", public_style_e_shell(8, 540), public_plan, 0),
        ("public-style-e-extension-fail-gap", public_style_e_shell(24, 540), public_plan, 2),
        ("public-style-e-extension-fail-body-width", public_style_e_shell(8, 710), public_plan, 2),
        ("public-style-e-extension-fail-text-align", public_style_e_shell(8, 540, "left"), public_plan, 2),
        ("package-l-semicolon-lines-pass", package_l_rule_shell(), package_plan, 0),
        ("package-l-semicolon-lines-fail-direction", package_l_rule_shell(True, "row"), package_plan, 2),
        ("package-render-overflow-pass", package_overflow_shell(280), package_overflow_plan, 0),
        ("package-render-overflow-fail", package_overflow_shell(360), package_overflow_plan, 2),
        ("package-carrier-width-pass", package_width_shell(710), package_overflow_plan, 0),
        ("package-carrier-width-fail", package_width_shell(790), package_overflow_plan, 2),
        ("package-b-room-token-wrap-pass", package_b_room_shell(101, True), package_b_plan, 0),
        ("package-b-room-token-wrap-fail", package_b_room_shell(101, False), package_b_plan, 2),
        ("package-b-multiline-breathing-pass", package_b_room_shell(101, True), package_b_plan, 0),
        ("package-b-multiline-breathing-fail", package_b_room_shell(77, True), package_b_plan, 2),
        ("default-body-font-isolation-pass", default_body_font_shell("PingFang SC"), default_body_font_plan, 0),
        ("default-body-font-isolation-fail", default_body_font_shell("Sky Heart Clear Serif SC"), default_body_font_plan, 2),
        ("module-boundary-pass", module_boundary_shell(0), module_boundary_plan, 0),
        ("module-boundary-fail-rooms-tail-padding", module_boundary_shell(80), module_boundary_plan, 2),
    ]
    if only_names is not None:
        cases.extend(
            (
                filename,
                (FIXTURES / filename).read_text(encoding="utf-8"),
                base_fixture_plan(filename, json.loads((FIXTURES / plan_name).read_text(encoding="utf-8"))),
                expected,
            )
            for filename, plan_name, expected in CASES
            if filename in only_names
        )
    if only_names is not None:
        unknown = sorted(set(only_names) - {name for name, _, _, _ in cases})
        failed.extend(f"unknown render case requested: {name}" for name in unknown)
    with tempfile.TemporaryDirectory(prefix="full-poster-render-gates-") as temp_dir:
        temp = pathlib.Path(temp_dir)
        for name, html, plan, expected in cases:
            if only_names is not None and name not in only_names:
                continue
            html_path = temp / f"{name}.html"
            plan_path = temp / f"{name}.json"
            html_path.write_text(with_required_module_entries(html), encoding="utf-8")
            plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
            report_path = temp / f"{name}.render-report.json"
            result = subprocess.run(
                [sys.executable, str(VALIDATOR), "--html", str(html_path), "--plan", str(plan_path), "--contract", str(CONTRACT), "--report", str(report_path)],
                text=True, capture_output=True,
            )
            synthetic_style_cases = {
                'package-oriental-other-layout-pass', 'package-oriental-content-increment-pass',
                'package-oriental-minimum-role-fail', 'package-oriental-narrow-single-header-pass',
                'package-oriental-wide-three-column-header-pass', 'package-oriental-root-missing-fail',
                'package-oriental-header-path-fail', 'package-oriental-benefit-font-fail'}
            if name in synthetic_style_cases:
                report = json.loads(report_path.read_text()) if report_path.is_file() else {}
                target = 'PACKAGE-ORIENTAL-STYLE-011'
                target_errors = [e for e in report.get('errors', []) if e.get('rule') == target]
                evaluated = any(target + ' gate checked' in check for check in report.get('checks', []))
                if result.returncode not in (0, 2) or not evaluated or (report.get('status') == 'failed' and report.get('failure_kind') != 'rule-violation') or bool(target_errors) != (expected == 2):
                    failed.append(f'render gate {name}: {target} expected {expected}, got {target_errors}; evaluated={evaluated}')
                continue
            if name.startswith("package-b-asset-fill-"):
                # Scope this regression to fill preservation; unrelated asset typography
                # must neither fail a positive nor make a negative falsely pass.
                report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.is_file() else {}
                rule_id = "PACKAGE-B-ASSET-FILL-029"
                evaluated = any(rule_id in check for check in report.get("checks", []))
                fill_errors = [error for error in report.get("errors", []) if error.get("rule") == rule_id]
                if not evaluated or bool(fill_errors) != (expected != 0):
                    failed.append(f"render gate {name}: fill rule expected {expected}, got {fill_errors}; evaluated={evaluated}")
                continue
            failure = render_case_failure(f"render gate {name}", expected, result, report_path)
            if failure:
                failed.append(failure)
    return failed


def run_png_dimension_cases() -> list[str]:
    failed = []
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("poster_asset_harness_under_test", HARNESS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory(prefix="full-poster-png-width-") as temp_dir:
        temp = pathlib.Path(temp_dir)
        for width, expected in ((790, True), (900, False)):
            path = temp / f"preview-{width}.png"
            header = b"\x89PNG\r\n\x1a\n" + (13).to_bytes(4, "big") + b"IHDR" + width.to_bytes(4, "big") + (100).to_bytes(4, "big")
            path.write_bytes(header)
            actual_width, actual_height = module.png_dimensions(path)
            accepted = actual_width == 790 and actual_height > 0
            if accepted != expected:
                failed.append(f"png width {width}: expected accepted={expected}, got {accepted}")
    return failed


def run_oriental_semantic_validator_execution_cases() -> list[str]:
    """Regression cases: oriental-semantic-validator-executed-pass,
    oriental-semantic-validator-missing-plan-fail, and
    oriental-semantic-validator-incomplete-report-fail.
    """
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("poster_asset_harness_oriental_validator", HARNESS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    failures = []
    base = {
        "modules": [{"id": "package-main"}],
        "preflight": {"poster_style": {"id": "oriental"}},
        "validators": ["package", "oriental-semantic"],
    }
    if module.validator_execution_errors(base, True):
        failures.append("oriental-semantic-validator-executed-pass")
    missing = {**base, "validators": ["package"]}
    if not any("oriental-semantic" in error for error in module.validator_execution_errors(missing, True)):
        failures.append("oriental-semantic-validator-missing-plan-fail")
    incomplete = {"package": {"passed": 1, "total": 1}, "zone1": {"passed": 0, "total": 1}}
    if not module.oriental_coverage_errors(base, incomplete):
        failures.append("oriental-semantic-validator-incomplete-report-fail")
    return failures


def run_validator_execution_cases() -> list[str]:
    """Regression cases: validator-execution-pass,
    validator-execution-missing-flag-fail, and
    validator-execution-package-omitted-fail.
    """
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("poster_asset_harness_validator_execution", HARNESS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    failures = []
    with tempfile.TemporaryDirectory(prefix="full-poster-validator-execution-") as temp_dir:
        source_pdf = pathlib.Path(temp_dir) / "source.pdf"
        source_pdf.write_bytes(b"%PDF-1.4\n%%EOF\n")
        base = {
            "modules": [{
                "id": "package-main",
                "package_route": {"source_pdf": str(source_pdf), "replay_required": True},
            }],
            "validators": ["package", "package-route"],
        }
        if module.validator_execution_errors(base, True):
            failures.append("validator-execution-pass")
        missing_flag = module.validator_execution_errors(base, False)
        if not any("--run-validators" in error for error in missing_flag):
            failures.append("validator-execution-missing-flag-fail")
        package_omitted = {**base, "validators": ["package-route"]}
        omitted_errors = module.validator_execution_errors(package_omitted, True)
        if not any("package validator is missing" in error for error in omitted_errors):
            failures.append("validator-execution-package-omitted-fail")
        unchanged = copy.deepcopy(base)
        unchanged["modules"][0]["package_route"]["replay_required"] = False
        unchanged["validators"] = ["package"]
        if module.validator_execution_errors(unchanged, True):
            failures.append("package-route-unchanged-skip-pass")
        changed_without_route = copy.deepcopy(base)
        changed_without_route["validators"] = ["package"]
        changed_errors = module.validator_execution_errors(changed_without_route, True)
        if not any("selected or replaced" in error for error in changed_errors):
            failures.append("package-route-changed-requires-replay-fail")
    return failures


def run_content_contract_cases() -> list[str]:
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("poster_asset_harness_content_test", HARNESS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    contract = {"version": 1, "zone1": {"sections": [
        {"id": "z1-1", "title": None, "body": "第一段正文。"},
        {"id": "z1-2", "title": None, "body": "第二段正文。"},
    ]}}
    passing = "<section data-zone1-section-id='z1-1'><p>第一段正文。</p></section><section data-zone1-section-id='z1-2'><p>第二段正文。</p></section>"
    extra_copy = passing.replace("第二段正文。", "第二段正文。全屋智能语音客控。")
    invented_title = passing.replace("data-zone1-section-id='z1-2'", "data-zone1-section-id='z1-2' data-zone1-section-title='自创小标题'")
    empty_heading = passing.replace("<p>第二段正文。</p>", "<h3 class='section-copy__title'></h3><p>第二段正文。</p>")
    failures = []
    if module.validate_content_contract(contract, passing):
        failures.append("content contract pass case failed")
    if not any("rendered text differs" in item for item in module.validate_content_contract(contract, extra_copy)):
        failures.append("content contract failed to reject extra Zone1 copy")
    if not any("forbids a section subtitle" in item for item in module.validate_content_contract(contract, invented_title)):
        failures.append("content contract failed to reject invented Zone1 subtitle")
    if not any("title:null forbids any heading/title node" in item for item in module.validate_content_contract(contract, empty_heading)):
        failures.append("content contract failed to reject an empty invented Zone1 heading node")
    contaminated = copy.deepcopy(contract)
    contaminated["store"] = {"name": "测试酒店", "address": "测试地址", "lead": "错误混入的一句话介绍"}
    if not any("store.lead is forbidden" in item for item in module.validate_content_contract(contaminated, passing)):
        failures.append("content contract failed to reject opener narrative contamination")
    unresolved = copy.deepcopy(contract)
    unresolved["source_routing_issues"] = [{"row": 26, "text": "错误混入的一句话介绍", "resolution_status": "unresolved"}]
    if not any("unresolved source_routing_issues" in item for item in module.validate_content_contract(unresolved, passing)):
        failures.append("content contract failed to reject unresolved source routing issue")
    return failures


def run_static_theme_title_cases() -> list[str]:
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("poster_asset_harness_static_structure", HARNESS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    plan = {"preflight": {
        "poster_style": {"id": "oriental"},
        "module_titles": {"package": "standard", "zone1": "none"},
        "package_style": {"id": "oriental"},
    }}
    canonical_title = """<header class='section-title' data-module-title='package'><i class='oriental-title-accent' aria-hidden='true'></i><h2>套餐详情</h2><div class='section-title__en'>PACKAGE DETAILS</div></header>"""
    package = """<section data-package-group='pkg-1' data-package-style='oriental'></section>"""
    passing = f"<main class='poster' data-style-variant='oriental'>{canonical_title}{package}</main>"
    wrong_owner = passing.replace("<main class='poster' data-style-variant='oriental'>", "<main class='poster'>").replace("data-package-style='oriental'", "data-style-variant='oriental'")
    ad_hoc_title = passing.replace(canonical_title, "<h2 class='module-title' data-module-title='package'>套餐详情</h2>")
    failures = []
    if module.validate_poster_theme_and_titles(plan, passing):
        failures.append("static Oriental theme/title pass case failed")
    wrong_owner_errors = module.validate_poster_theme_and_titles(plan, wrong_owner)
    if not any("belongs only to .poster" in item for item in wrong_owner_errors):
        failures.append("static theme ownership failed to reject Package using the global marker")
    title_errors = module.validate_poster_theme_and_titles(plan, ad_hoc_title)
    if not any("Ad-hoc .module-title" in item for item in title_errors):
        failures.append("static title DOM failed to reject an ad-hoc module title")
    return failures


def run_gradient_structure_cases() -> list[str]:
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("poster_asset_harness_gradient_test", HARNESS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    failures = []
    original = "linear-gradient(180deg,#fff 35.99%,rgba(255,255,255,.1) 101.72%)"
    recolored = "linear-gradient(180deg,#f4efe6 35.99%,rgba(244,239,230,.1) 101.72%)"
    if module.gradient_signature(original) != module.gradient_signature(recolored):
        failures.append("gradient structure rejected a color-only theme adaptation")
    if module.gradient_signature(original) == module.gradient_signature("#fff"):
        failures.append("gradient structure failed to reject gradient-to-flat downgrade")
    if module.gradient_signature(original) == module.gradient_signature("radial-gradient(circle,#fff,#000)"):
        failures.append("gradient structure failed to reject gradient type replacement")
    three_stop = "linear-gradient(180deg,#fff 0%,rgba(255,255,255,.5) 58%,transparent 100%)"
    two_stop = "linear-gradient(180deg,#fff 0%,transparent 100%)"
    if module.gradient_signature(three_stop) == module.gradient_signature(two_stop):
        failures.append("gradient structure failed to preserve stop count/positions")
    css = {
        ".layout-split3": {"display": "flex"},
        ".layout-split3 .split::before": {"content": '""', "width": "16px"},
        ".price-row .num": {"font-size": "40px"},
        ".unrelated .split": {"display": "grid"},
        ".unrelated": {"display": "block"},
    }
    closure = module.asset_selector_closure(css, ["layout-split3", "split", "price-row"], [".layout-split3"])
    if ".layout-split3 .split::before" not in closure or ".price-row .num" not in closure or ".unrelated .split" in closure or ".unrelated" in closure:
        failures.append(f"asset selector closure is incomplete or over-broad: {closure}")
    return failures


def run_package_family_cases() -> list[str]:
    # Registered cases: package-route-evidence-pass, package-route-evidence-layout-mismatch-fail,
    # package-route-source-facts-pass, package-route-source-facts-missing-fail,
    # package-route-derived-candidates-fail, package-ranked-candidates-pass,
    # package-ranked-candidates-model-mismatch-fail, package-assessment-object-format-fail,
    # package-eligible-layouts-retired-fail, package-recommended-layout-retired-fail,
    # package-assessment-status-retired-fail.
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("poster_asset_harness_family_test", HARNESS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    asset = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/assets/oriental/package-A-oriental.html"
    base_facts_v2 = {
        "version": 2,
        "package_groups": [{
            "id": "pkg-1", "title": "测试套餐", "presentation": "explicit_room_groups",
            "prices": [{"id": "p1", "label": "1晚599元"}, {"id": "p2", "label": "2晚999元"}],
            "room_groups": [{"id": "r1", "rooms": ["测试房型"], "price_refs": ["p1", "p2"]}],
        }],
        "benefits": {"scope": "shared_all", "shared_items": ["早餐"]},
        "rules": {"scope": "shared_all", "items": ["有效期内使用"]},
        "grouping": {"dimension": "none"},
    }
    base_module = {
        "id": "package-main",
        "asset": str(asset),
        "package_group": "pkg-1",
        "package_family": {"layout": "A", "variant": "oriental", "provided_roles": ["price-room", "benefits", "rules"]},
        "package_route": {"source_facts_v2": base_facts_v2},
        "reused_classes": ["card"],
        "required_selectors": [".card"],
        "required_dom_chains": ["card>card__head"],
    }
    plan = {"version": 1, "modules": [base_module], "preflight": {"package_style": {"id": "default"}}}
    contract = {"package": {"package_groups": [{"id": "pkg-1", "benefits": [{"text": "早餐"}], "rules": [{"key": "日期", "value": "即日起"}]}]}}
    passing = """<section data-package-group='pkg-1' data-package-family='A-oriental' data-layout='A' data-package-style='oriental' data-benefits-state='present' data-rules-state='present'><div data-package-role='price-room'></div><div data-package-role='benefits'></div><div data-package-role='rules'></div></section>"""
    failures = []
    shape_errors = module.validate_plan_shape(plan)
    if shape_errors:
        failures.append(f"package-family-oriental-pass plan failed: {shape_errors}")
    if module.validate_package_family_output(plan, passing, contract):
        failures.append("package-family-oriental-pass output failed")
    missing_facts = copy.deepcopy(plan)
    del missing_facts["modules"][0]["package_route"]["source_facts_v2"]
    missing_facts["modules"][0]["package_route"]["source_facts"] = {"sku_count": 1}
    if not any("source_facts_v2 is required" in item for item in module.validate_plan_shape(missing_facts)):
        failures.append("package-route-source-facts-missing-fail was not rejected")
    derived_pool = copy.deepcopy(plan)
    title_facts_v2 = copy.deepcopy(base_facts_v2)
    title_facts_v2["package_groups"][0]["presentation"] = "title_with_prices"
    derived_pool["modules"][0]["package_route"].update({"source_facts_v2": title_facts_v2, "ranked_candidates": ["J"]})
    derived_errors = module.validate_plan_shape(derived_pool)
    if not any("ranked_candidates is derived" in item for item in derived_errors):
        failures.append(f"package-route-derived-candidates-fail was not rejected: {derived_errors}")
    mixed_plan = copy.deepcopy(plan)
    mixed_plan["modules"][0]["asset"] = str(pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/assets/oriental/package-B-oriental.html")
    mixed_errors = module.validate_plan_shape(mixed_plan)
    if not any("Oriental package family A must use" in item for item in mixed_errors):
        failures.append(f"package-family-oriental-cross-layout-fail was not rejected: {mixed_errors}")
    unregistered_oriental = copy.deepcopy(plan)
    unregistered_oriental["modules"][0]["asset"] = str(
        pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/assets/package-M-p11-side-benefits.html"
    )
    unregistered_oriental["modules"][0]["package_family"]["layout"] = "M"
    m_facts_v2 = copy.deepcopy(base_facts_v2)
    m_facts_v2["benefits"] = {"scope": "per_price", "bindings": [{"scope": "per_price", "price_refs": ["p1"], "items": ["早餐"]}]}
    unregistered_oriental["modules"][0]["package_route"] = {"source_facts_v2": m_facts_v2}
    unregistered_errors = module.validate_plan_shape(unregistered_oriental)
    if not any("no registered complete family asset" in item for item in unregistered_errors):
        failures.append(f"package-family-unregistered-oriental-fail was not rejected: {unregistered_errors}")
    missing_role = passing.replace("<div data-package-role='benefits'></div>", "")
    if not any("missing in-root package roles" in item for item in module.validate_package_family_output(plan, missing_role, contract)):
        failures.append("package-family missing benefits role was not rejected")
    explicit_none = """<section data-package-group='pkg-1' data-package-family='A-oriental' data-layout='A' data-package-style='oriental' data-benefits-state='explicit-none' data-rules-state='explicit-none'><div data-package-role='price-room'></div></section>"""
    explicit_none_plan = copy.deepcopy(plan)
    explicit_none_plan["modules"][0]["package_route"]["source_facts_v2"]["benefits"] = {"scope": "none", "evidence_quote": "无套餐权益"}
    explicit_none_plan["modules"][0]["package_route"]["source_facts_v2"]["rules"] = {"scope": "none", "evidence_quote": "无使用规则"}
    if module.validate_package_family_output(explicit_none_plan, explicit_none, contract):
        failures.append("package-family explicit-none output was incorrectly rejected")
    missing_state = passing.replace(" data-benefits-state='present'", "")
    if not any("unresolved" in item for item in module.validate_package_family_output(plan, missing_state, contract)):
        failures.append("package-family missing state was not rejected as unresolved")
    source_state_plan = copy.deepcopy(plan)
    source_state_plan["modules"][0]["package_route"]["source_facts_v2"] = {
        "version": 2,
        "package_groups": [{
            "id": "pkg-1",
            "title": "测试套餐",
            "presentation": "explicit_room_groups",
            "prices": [{"id": "p1", "label": "1晚999元"}],
            "room_groups": [{"id": "r1", "rooms": ["大床房"], "price_refs": ["p1"]}],
        }],
        "benefits": {"scope": "none", "evidence_quote": "无套餐权益"},
        "rules": {"scope": "shared_all"},
        "grouping": {"dimension": "none"},
    }
    state_mismatch_errors = module.validate_package_family_output(source_state_plan, passing, contract)
    if not any("does not match frozen source_facts_v2 state" in item for item in state_mismatch_errors):
        failures.append("package-family rendered state did not match frozen source state")
    incomplete_family = copy.deepcopy(plan)
    incomplete_family["modules"][0]["package_family"]["provided_roles"] = ["price-room"]
    if not any("must declare exactly price-room, benefits, and rules" in item for item in module.validate_plan_shape(incomplete_family)):
        failures.append("package-family incomplete provided_roles was not rejected")
    route_mismatch = copy.deepcopy(plan)
    route_mismatch["modules"][0]["package_route"]["selected_layout"] = "B"
    if not any("package_route.selected_layout is derived" in item for item in module.validate_plan_shape(route_mismatch)):
        failures.append("package-route-evidence-layout-mismatch-fail was not rejected")
    h_bias = copy.deepcopy(plan)
    h_bias["modules"][0]["package_family"]["layout"] = "H"
    h_bias["modules"][0]["package_route"] = {"source_facts_v2": copy.deepcopy(base_facts_v2)}
    h_bias_errors = module.validate_plan_shape(h_bias)
    if not any("package_route.selected_layout must equal package_family.layout" in item for item in h_bias_errors):
        failures.append(f"package-route-h-bias-fail was not rejected: {h_bias_errors}")
    semantic_e = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/assets/package-E-shanxuepan.html"
    semantic_roles = module.package_asset_roles(semantic_e.read_text(encoding="utf-8"), "E")
    if semantic_roles != {"price-room", "benefits", "rules"}:
        failures.append(f"package-family-semantic-role-pass failed to read E roles: {sorted(semantic_roles)}")
    class_only_html = '<div class="tiers"></div><div class="benefits"></div><div class="tier-rules"></div>'
    if module.package_asset_roles(class_only_html, "E"):
        failures.append("package-family-class-only-fail inferred roles from class names")
    semantic_module = copy.deepcopy(base_module)
    tier_facts_v2 = copy.deepcopy(base_facts_v2)
    # A valid tier fixture needs actual distinct package tiers, not just a tier
    # label on the original single-room-group/multiple-price relationship.
    tier_facts_v2["package_groups"][0]["title"] = "庭院档套餐"
    tier_facts_v2["package_groups"].append({
        "id": "pkg-2", "title": "景观档套餐", "presentation": "explicit_room_groups",
        "prices": [{"id": "p3", "label": "1晚799元"}, {"id": "p4", "label": "2晚1399元"}],
        "room_groups": [{"id": "r2", "rooms": ["景观房型"], "price_refs": ["p3", "p4"]}],
    })
    tier_facts_v2["grouping"] = {"dimension": "tier"}
    semantic_module.update({
        "asset": str(semantic_e),
        "package_family": {"layout": "E", "variant": "default", "provided_roles": ["price-room", "benefits", "rules"]},
        "package_route": {"source_facts_v2": tier_facts_v2},
    })
    semantic_errors = module.validate_plan_shape({"version": 1, "modules": [semantic_module], "preflight": {"package_style": {"id": "default"}}})
    if semantic_errors:
        failures.append(f"package-family-semantic-role-pass plan failed: {semantic_errors}")
        # Later mutations require the candidate table generated by this valid
        # baseline. Report setup failure instead of crashing on a missing key.
        return failures
    recorded_override = copy.deepcopy(semantic_module)
    recorded_override["asset"] = str(pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/assets/package-F-wangshanxue.html")
    recorded_override["package_family"]["layout"] = "F"
    recorded_override["package_route"] = {
        "source_facts_v2": copy.deepcopy(tier_facts_v2),
        "selection_override": {
            "selected_layout": "F",
            "source": "full-poster-contract",
            "reason": "线框需要类别｜房型连续行",
            "quote": "按类别｜房型结构使用 F",
        },
    }
    recorded_errors = module.validate_plan_shape({"version": 1, "modules": [recorded_override], "preflight": {"package_style": {"id": "default"}}})
    if recorded_errors:
        failures.append(f"package-route-recorded-override-pass failed: {recorded_errors}")
    unrecorded_override = copy.deepcopy(recorded_override)
    del unrecorded_override["package_route"]["selection_override"]
    unrecorded_errors = module.validate_plan_shape({"version": 1, "modules": [unrecorded_override], "preflight": {"package_style": {"id": "default"}}})
    if not any("package_route.selected_layout must equal package_family.layout" in item for item in unrecorded_errors):
        failures.append(f"package-route-unrecorded-override-fail was not rejected: {unrecorded_errors}")
    reasons = recorded_override["package_route"].get("candidate_assessment", [])
    if not reasons or not all("来源关系为" in item.get("reason", "") for item in reasons):
        failures.append(f"package-assessment-source-aware-pass failed: {reasons}")
    wrong_rank = copy.deepcopy(semantic_module)
    wrong_rank["package_route"]["ranked_candidates"] = ["F", "E"]
    wrong_rank_errors = module.validate_plan_shape({"version": 1, "modules": [wrong_rank], "preflight": {"package_style": {"id": "default"}}})
    if not any("ranked_candidates is derived" in item for item in wrong_rank_errors):
        failures.append(f"package-ranked-candidates-model-mismatch-fail was not rejected: {wrong_rank_errors}")
    object_assessment = copy.deepcopy(semantic_module)
    object_assessment["package_route"]["candidate_assessment"] = {
        "E": {"status": "selected", "reason": "legacy object"},
        "F": {"status": "rejected", "reason": "legacy object"},
    }
    object_errors = module.validate_plan_shape({"version": 1, "modules": [object_assessment], "preflight": {"package_style": {"id": "default"}}})
    if not any("candidate_assessment is derived" in item for item in object_errors):
        failures.append(f"package-assessment-object-format-fail was not rejected: {object_errors}")
    duplicate_candidates = copy.deepcopy(semantic_module)
    duplicate_candidates["package_route"]["eligible_layouts"] = ["E", "F"]
    duplicate_errors = module.validate_plan_shape({"version": 1, "modules": [duplicate_candidates], "preflight": {"package_style": {"id": "default"}}})
    if not any("eligible_layouts is retired" in item for item in duplicate_errors):
        failures.append(f"package-eligible-layouts-retired-fail was not rejected: {duplicate_errors}")
    duplicate_selection = copy.deepcopy(semantic_module)
    duplicate_selection["package_route"]["recommended_layout"] = "E"
    duplicate_selection_errors = module.validate_plan_shape({"version": 1, "modules": [duplicate_selection], "preflight": {"package_style": {"id": "default"}}})
    if not any("recommended_layout is retired" in item for item in duplicate_selection_errors):
        failures.append(f"package-recommended-layout-retired-fail was not rejected: {duplicate_selection_errors}")
    duplicate_status = copy.deepcopy(semantic_module)
    duplicate_status["package_route"]["candidate_assessment"][0]["status"] = "selected"
    duplicate_status_errors = module.validate_plan_shape({"version": 1, "modules": [duplicate_status], "preflight": {"package_style": {"id": "default"}}})
    if not any("status is retired" in item for item in duplicate_status_errors):
        failures.append(f"package-assessment-status-retired-fail was not rejected: {duplicate_status_errors}")
    return failures


def base_harness_plan(image_path: pathlib.Path) -> dict:
    content_contract = image_path.parent / "content-contract.json"
    content_contract.write_text(json.dumps({
        "version": 1,
        "source": "regression fixture",
        "zone1": {"sections": [{"id": "z1-1", "title": None, "body": "测试正文"}]},
    }, ensure_ascii=False), encoding="utf-8")
    return {
        "version": 1,
        "project": "full-poster-hardening-regression",
        "image_package": str(image_path),
        "full_poster_contract": str(CONTRACT),
        "content_contract": str(content_contract),
        "preflight": {
            "version": 1,
            "module_titles": {"hero": "none", "zone1": "none"},
            "hero_topbar": {"contrast": "pass", "address": "「浙江·丽水」"},
            "hero_fade": {"state": "enabled", "curve": "smoothstep-v1", "height_px": 280, "poster_ground": "#eef1e8"},
            "zone1": {
                "opener_title_mode": "single",
                "opener_title": {"source": "松阳桃野民宿", "display_lines": ["松阳桃野民宿"], "font_size_px": 44},
                "photo_signature": {},
                "composition": [],
                "layout_decisions": [{
                    "section_id": "z1-1",
                    "image_signature": {"landscape": 0, "portrait": 0},
                    "eligible_layouts": ["text-only"],
                    "selected": "text-only",
                    "reasons": ["Regression fixture has no Zone1 photographs."]
                }],
            },
        },
        "modules": [
            {
                "id": "hero-topbar",
                "asset": "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-hero/assets/hero-topbar-pig-logo.html",
                "reused_classes": ["hero", "hero__top", "hero__logo", "hero__addr"],
                "required_dom_chains": ["hero>hero__top", "hero__top>hero__logo", "hero__top>hero__addr"],
                "required_selectors": [".hero", ".hero__top", ".hero__logo", ".hero__addr"],
            },
            {
                "id": "zone1-opener",
                "asset": "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-public-area/assets/style-A-yuemushan.html",
                "reused_classes": ["heading", "heading__title", "heading__addr"],
                "required_dom_chains": ["heading>heading__title", "heading>heading__addr"],
                "required_selectors": [".heading", ".heading__title", ".heading__addr"],
            },
        ],
    }


def run_pdf_zone1_boundary_case() -> list[str]:
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("wireframe_parser_under_test", ROOT / "scripts/parse_wireframe_unified.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    payload = module.parse_public_area_pdf({"raw_rows": [
        {"row": 38, "cells": ["介绍3:融合纳西文化和现代雅致空间。"]},
        {"row": 42, "cells": ["全屋智能语音客控：电动窗帘、灯光、空调语音一键操控；"]},
        {"row": 44, "cells": ["公区介绍", "完善休闲配套：公区水吧配备微波炉；"]},
        {"row": 48, "cells": ["墨韵禅心·雅致大床房：1张1.8米大床|25-30平方米"]},
    ], "zone2_rows": [], "zone2_items": []})
    sections = payload["zone1"]["sections"]
    if len(sections) != 1 or sections[0]["body"] != "融合纳西文化和现代雅致空间。":
        return [f"PDF Zone1 boundary regression failed: {sections}"]
    stopped_rows = {item["row"] for item in payload["zone1"]["unassigned_rows"]}
    if stopped_rows != {42, 44, 48}:
        return [f"PDF Zone1 unassigned row regression failed: {stopped_rows}"]
    return []


def run_zone1_five_mixed_mosaic_cases() -> list[str]:
    """zone1-five-mosaic-3p2l-pass / zone1-five-mosaic-3l2p-removed-fail."""
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("five_mixed_harness", HARNESS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    failures: list[str] = []
    for signature, expected in (
        ({"landscape": 2, "portrait": 3}, "layout-5mosaic-3p2l"),
    ):
        valid = {"layout_decisions": [{
            "section_id": "z1-s2",
            "image_signature": signature,
            "eligible_layouts": [expected],
            "selected": expected,
            "reasons": ["Exact mixed five-photo signature uses its orientation-safe mosaic."],
        }]}
        errors = module.validate_layout_decisions(valid)
        if errors:
            failures.append(f"zone1-five-mixed-mosaic-pass rejected {signature}: {errors}")
        invalid = copy.deepcopy(valid)
        invalid["layout_decisions"][0]["eligible_layouts"].append("legacy-sequence")
        invalid["layout_decisions"][0]["selected"] = "legacy-sequence"
        errors = module.validate_layout_decisions(invalid)
        if not any("mixed_five_mosaic_override" in error for error in errors):
            failures.append(f"zone1-five-mixed-mosaic-fail accepted {signature}: {errors}")
        authorized = copy.deepcopy(invalid)
        authorized["layout_decisions"][0]["mixed_five_mosaic_override"] = {
            "authorized_by": "current-user",
            "reason": "User explicitly requested the legacy sequence for this section.",
        }
        errors = module.validate_layout_decisions(authorized)
        if errors:
            failures.append(f"zone1-five-mixed-mosaic authorized override rejected {signature}: {errors}")
    removed = {"layout_decisions": [{
        "section_id": "z1-s3",
        "image_signature": {"landscape": 3, "portrait": 2},
        "eligible_layouts": ["layout-5mosaic-3l2p"],
        "selected": "layout-5mosaic-3l2p",
        "reasons": ["Removed layout fixture."],
    }]}
    errors = module.validate_layout_decisions(removed)
    if not any("has been removed" in error for error in errors):
        failures.append(f"zone1-five-mosaic-3l2p-removed-fail accepted removed layout: {errors}")
    retained = {"layout_decisions": [{
        "section_id": "z1-s3",
        "image_signature": {"landscape": 3, "portrait": 2},
        "eligible_layouts": ["layout-1plus-pairs"],
        "selected": "layout-1plus-pairs",
        "reasons": ["Use the retained one-landscape plus two mixed pairs recipe."],
    }]}
    errors = module.validate_layout_decisions(retained)
    if errors:
        failures.append(f"zone1 3L2P retained recipe rejected: {errors}")
    return failures


def run_zone2_five_mosaic_cases() -> list[str]:
    """zone2-five-mosaic-2l3p-pass / zone2-five-mosaic-f6-fail."""
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("zone2_five_mosaic_harness", HARNESS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    valid = {"layout_decisions": [{
        "section_id": "z2-1",
        "image_signature": {"landscape": 2, "portrait": 3},
        "eligible_layouts": ["layout-5mosaic-3p2l"],
        "selected": "layout-5mosaic-3p2l",
        "reasons": ["Exact mixed five-photo signature uses the shared mosaic."],
    }]}
    failures: list[str] = []
    errors = module.validate_zone2_layout_decisions(valid)
    if errors:
        failures.append(f"zone2-five-mosaic-2l3p-pass rejected: {errors}")
    invalid = copy.deepcopy(valid)
    invalid["layout_decisions"][0]["eligible_layouts"] = ["f6"]
    invalid["layout_decisions"][0]["selected"] = "f6"
    errors = module.validate_zone2_layout_decisions(invalid)
    if not any("requires layout-5mosaic-3p2l" in error for error in errors):
        failures.append(f"zone2-five-mosaic-f6-fail accepted: {errors}")
    return failures


def run_pdf_zone2_body_case() -> list[str]:
    """Regression cases: zone2-source-body-parser-pass and zone2-source-body-parser-false-positive-fail."""
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("wireframe_zone2_body_parser_under_test", ROOT / "scripts/parse_wireframe_unified.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    rows = [
        {"row": 50, "text": "公共设施", "cells": ["公共设施"], "cell_count": 1},
        {"row": 51, "text": "全景落地玻璃窗｜壁炉休憩区", "cells": ["全景落地玻璃窗｜壁炉休憩区"], "cell_count": 1},
        {"row": 52, "text": "超大全景公区，以巨幅玻璃幕墙模糊室内外界限", "cells": ["超大全景公区，以巨幅玻璃幕墙模糊室内外界限"], "cell_count": 1},
    ]
    payload = module.parse_public_area_pdf({
        "raw_rows": [],
        "zone2_rows": rows,
        "zone2_items": ["全景落地玻璃窗", "壁炉休憩区", "超大全景公区，以巨幅玻璃幕墙模糊室内外界限"],
    })
    zone2 = payload["zone2"]
    errors = []
    if zone2.get("body") != "超大全景公区，以巨幅玻璃幕墙模糊室内外界限":
        errors.append(f"PDF Zone2 body extraction failed: {zone2}")
    if zone2.get("body_source_rows") != [52]:
        errors.append(f"PDF Zone2 body source rows failed: {zone2}")
    if [item["name"] for item in zone2.get("items", [])] != ["全景落地玻璃窗", "壁炉休憩区"]:
        errors.append(f"PDF Zone2 body leaked into item names: {zone2}")
    item_only = module.parse_public_area_pdf({
        "raw_rows": [],
        "zone2_rows": rows[:2],
        "zone2_items": ["全景落地玻璃窗", "壁炉休憩区"],
    })["zone2"]
    if item_only.get("body") is not None or item_only.get("body_source_rows") != []:
        errors.append(f"PDF Zone2 facility names were falsely promoted to body: {item_only}")
    return errors


def run_zone2_sn_section_binding_cases() -> list[str]:
    """Regression cases: zone2-sn-natural-order-pass, zone2-sn-count-mismatch-fail, zone2-sn-html-binding-fail."""
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("image_package_sn_parser_under_test", ROOT / "scripts/parse_image_package.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    records = []
    for group in ("s10", "s2", "s1"):
        records.append({"module": "zone2", "group": group, "relative_path": f"zone2/{group}/1.jpg"})
    grouped = module.group_images(records)
    failures = []
    order = [item["source_group"] for item in grouped["zone2"]["sections"]]
    if order != ["s1", "s2", "s10"]:
        failures.append(f"zone2-sn-natural-order-pass failed: {order}")
    mismatch = module.reconcile(
        {"counts": {"zone2_section_count": 2}, "public_area": {"zone2": {"section_count": 2, "sections": [{}, {}]}}},
        grouped,
    )
    check = next(item for item in mismatch["checks"] if item["label"] == "zone2 sections vs zone2 sN groups")
    if check["status"] != "images_more_than_wireframe" or mismatch["zone2_section_bindings"]:
        failures.append(f"zone2-sn-count-mismatch-fail was not rejected: {mismatch}")
    harness_spec = importlib.util.spec_from_file_location("zone2_binding_harness_under_test", HARNESS)
    harness = importlib.util.module_from_spec(harness_spec)
    assert harness_spec.loader is not None
    harness_spec.loader.exec_module(harness)
    bad_contract = {
        "version": 1,
        "zone1": {"sections": [{"id": "z1-1", "title": None, "body": "正文"}]},
        "zone2": {"title_semantic_role": "module_title", "items": [
            {"name": "设施", "semantic_role": "facility_item", "photo_count": 1, "render_label": True}
        ], "sections": [{"id": "z2-1", "section_index": 1, "source_group": "s2", "photo_count": 1, "required_image_paths": ["zone2/s2/1.jpg"]}]},
    }
    if not any("bind z2-1 to s1" in error for error in harness.validate_content_contract(bad_contract)):
        failures.append("zone2-sn-html-binding-fail was not rejected")
    ownership_contract = {
        "version": 1,
        "zone1": {"sections": [{"id": "z1-1", "title": None, "body": "正文"}]},
        "zone2": {
            "title_semantic_role": "module_title",
            "items": [
                {"id": "z2-1", "semantic_role": "section_group", "photo_count": 1, "render_label": False, "body": "第一段"},
                {"id": "z2-2", "semantic_role": "section_group", "photo_count": 1, "render_label": False, "body": "第二段"},
            ],
            "sections": [
                {"id": "z2-1", "section_index": 1, "source_group": "s1", "photo_count": 1, "required_image_paths": ["zone2/s1/1.jpg"], "item_refs": ["z2-1"], "body_ref": "zone2.items[0].body"},
                {"id": "z2-2", "section_index": 2, "source_group": "s2", "photo_count": 1, "required_image_paths": ["zone2/s2/1.jpg"], "item_refs": ["z2-2"], "body_ref": "zone2.items[1].body"},
            ],
        },
    }
    if harness.validate_content_contract(ownership_contract):
        failures.append(f"zone2 section copy ownership pass contract was rejected: {harness.validate_content_contract(ownership_contract)}")
    swapped = copy.deepcopy(ownership_contract)
    swapped["zone2"]["sections"][0]["body_ref"] = "zone2.items[1].body"
    swapped["zone2"]["sections"][1]["body_ref"] = "zone2.items[0].body"
    if not any("same section" in error for error in harness.validate_content_contract(swapped)):
        failures.append("zone2-section-copy-ownership-swapped-fail was not rejected during preflight")
    legacy_sections = harness.zone2_sections_from_image_package({"modules": {"zone2": {"groups": {
        "s2": {"image_count": 2, "images": [{}, {}]}, "s1": {"image_count": 1, "images": [{}]}
    }}}})
    if [item["source_group"] for item in legacy_sections] != ["s1", "s2"]:
        failures.append(f"legacy Zone2 sN groups bypassed natural-order section derivation: {legacy_sections}")
    return failures


def run_pdf_opener_contamination_case() -> list[str]:
    scripts_path = str(ROOT / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location("wireframe_opener_parser_under_test", ROOT / "scripts/parse_wireframe_unified.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    payload = module.parse_public_area_pdf({"raw_rows": [
        {"row": 24, "cells": ["门店信息 01", "曼园|宋风雪景度假酒店(丽江古城南门店)"]},
        {"row": 25, "cells": ["地址：云南省丽江市古城区祥和路昭庆村77号"]},
        {"row": 26, "cells": ["绍+房型信息)", "择一处宋风雅境，近揽古城烟火，远观玉龙雪色，"]},
        {"row": 34, "cells": ["民宿介绍", "介绍1:合法的Zone1正文。"]},
    ], "zone2_rows": [], "zone2_items": []})
    issues = payload["opener"].get("unassigned_rows", [])
    if len(issues) != 1 or issues[0].get("row") != 26 or "择一处宋风雅境" not in issues[0].get("text", ""):
        return [f"PDF opener contamination regression failed: {issues}"]
    if any("择一处宋风雅境" in section.get("body", "") for section in payload["zone1"]["sections"]):
        return ["PDF opener contamination was silently promoted into Zone1"]
    return []


def run_harness_cases() -> list[str]:
    failed = []
    with tempfile.TemporaryDirectory(prefix="full-poster-harness-regression-") as temp_dir:
        temp = pathlib.Path(temp_dir)
        image_path = temp / "images.json"
        image_path.write_text(json.dumps({"modules": {"zone1": {"groups": {}}}}), encoding="utf-8")
        base = base_harness_plan(image_path)
        cases = []
        cases.append(("pass", base, 0, ""))
        missing_address = copy.deepcopy(base)
        missing_address["preflight"]["hero_topbar"].pop("address")
        cases.append(("missing-topbar-address", missing_address, 2, "address must match"))
        short_36 = copy.deepcopy(base)
        short_36["preflight"]["zone1"]["opener_title"]["font_size_px"] = 36
        cases.append(("short-zone1-36px", short_36, 2, "font step-down requires"))
        paren_single = copy.deepcopy(base)
        paren_single["preflight"]["zone1"]["opener_title_mode"] = "single"
        paren_single["preflight"]["zone1"]["opener_title"] = {"source": "曼园｜宋风雪景度假酒店（丽江古城南门店）", "display_lines": ["曼园｜宋风雪景度假酒店（丽江古城南门店）"], "font_size_px": 44}
        cases.append(("paren-zone1-must-break", paren_single, 2, "trailing parenthetical suffix must be preserved intact as the second line"))
        removed_pipe = copy.deepcopy(base)
        removed_pipe["preflight"]["zone1"]["opener_title_mode"] = "semantic-two-line"
        removed_pipe["preflight"]["zone1"]["opener_title"] = {"source": "曼园｜宋风雪景度假酒店（丽江古城南门店）", "display_lines": ["曼园", "宋风雪景度假酒店（丽江古城南门店）"], "font_size_px": 44}
        cases.append(("pipe-zone1-must-remain", removed_pipe, 2, "all preceding symbols including ｜/| remain on line one"))
        old_fade = copy.deepcopy(base)
        old_fade["preflight"]["hero_fade"]["curve"] = "figma-three-stop"
        cases.append(("old-fade-curve", old_fade, 2, "curve must be smoothstep-v1"))

        missing_root = temp / "skills" / "hotel-poster-missing-gate"
        fake_asset = missing_root / "assets" / "fake.html"
        fake_asset.parent.mkdir(parents=True)
        fake_asset.write_text("<section class=\"fake\"></section>", encoding="utf-8")
        missing_contract = {
            "version": 1,
            "project": "missing-atomic-gate-contract",
            "image_package": str(image_path),
            "full_poster_contract": str(CONTRACT),
            "preflight": {"version": 1, "module_titles": {}},
            "modules": [{
                "id": "fake",
                "asset": str(fake_asset),
                "reused_classes": ["fake"],
                "required_dom_chains": [],
                "required_selectors": [".fake"],
            }],
        }
        cases.append(("missing-atomic-contract", missing_contract, 2, "required machine gate contract is missing"))

        invalid_root = temp / "skills" / "hotel-poster-invalid-gate"
        invalid_asset = invalid_root / "assets" / "fake.html"
        invalid_asset.parent.mkdir(parents=True)
        invalid_asset.write_text("<section class=\"fake\"></section>", encoding="utf-8")
        invalid_plan = copy.deepcopy(missing_contract)
        invalid_plan["project"] = "invalid-atomic-gate-contract"
        invalid_plan["modules"][0]["asset"] = str(invalid_asset)
        fake_contract = invalid_root / "references" / "gate-contract.json"
        fake_contract.parent.mkdir(parents=True)
        fake_contract.write_text(json.dumps({
            "version": 1,
            "skill": "hotel-poster-invalid-gate",
            "rules": [{
                "id": "FAKE-HARD-001",
                "level": "hard",
                "checker": ["human-visual"],
                "description": "Intentionally invalid hard rule for fail-closed regression.",
            }],
        }), encoding="utf-8")
        cases.append(("hard-rule-without-machine-checker", invalid_plan, 2, "is hard but has no machine checker"))

        for name, plan, expected, message in cases:
            plan_path = temp / f"{name}.json"
            report_path = temp / f"{name}-report.json"
            plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(HARNESS), "preflight", "--plan", str(plan_path), "--images", str(image_path), "--report", str(report_path)],
                text=True,
                capture_output=True,
            )
            output = result.stdout + result.stderr
            if result.returncode != expected or (message and message not in output):
                failed.append(f"harness {name}: expected {expected}/{message!r}, got {result.returncode}: {output}")
            if name == "pass" and report_path.is_file():
                coverage = json.loads(report_path.read_text(encoding="utf-8")).get("gate_coverage", {})
                selected = {item.get("skill") for item in coverage.get("skills", [])}
                if coverage.get("status") != "covered" or selected != {"hotel-poster-hero", "hotel-poster-public-area"}:
                    failed.append(f"harness pass: atomic gate auto-discovery/coverage differs: {coverage}")
    return failed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-case", action="append", default=[], help="Run only the named atomic render case; repeatable.")
    args = parser.parse_args()
    if args.render_case:
        failed = run_render_gate_cases(set(args.render_case))
        if failed:
            for message in failed:
                print(f"[FAIL] {message}", file=sys.stderr)
            return 2
        print(f"[ok] {len(args.render_case)} selected render case(s) passed")
        return 0
    failed = []
    with tempfile.TemporaryDirectory(prefix="full-poster-base-render-") as temp_dir:
        temp = pathlib.Path(temp_dir)
        for filename, plan_name, expected in CASES:
            html_path = temp / filename
            html_path.write_text(with_required_module_entries((FIXTURES / filename).read_text(encoding="utf-8")), encoding="utf-8")
            plan_path = temp / (filename + '.plan.json')
            plan_path.write_text(json.dumps(base_fixture_plan(filename, json.loads((FIXTURES / plan_name).read_text()))))
            report_path = temp / f"{filename}.render-report.json"
            result = subprocess.run(
                [sys.executable, str(VALIDATOR), "--html", str(html_path), "--plan", str(plan_path), "--contract", str(CONTRACT), "--report", str(report_path)],
                text=True,
                capture_output=True,
            )
            failure = render_case_failure(filename, expected, result, report_path)
            if failure:
                failed.append(failure)
    failed.extend(run_harness_cases())
    failed.extend(run_render_gate_cases())
    failed.extend(run_png_dimension_cases())
    failed.extend(run_validator_execution_cases())
    failed.extend(run_oriental_semantic_validator_execution_cases())
    failed.extend(run_content_contract_cases())
    failed.extend(run_static_theme_title_cases())
    failed.extend(run_gradient_structure_cases())
    failed.extend(run_package_family_cases())
    failed.extend(run_pdf_zone1_boundary_case())
    failed.extend(run_zone1_five_mixed_mosaic_cases())
    failed.extend(run_zone2_five_mosaic_cases())
    failed.extend(run_pdf_zone2_body_case())
    failed.extend(run_zone2_sn_section_binding_cases())
    failed.extend(run_pdf_opener_contamination_case())
    if failed:
        for message in failed:
            print(f"[FAIL] {message}", file=sys.stderr)
        return 2
    print(f"[ok] {len(CASES)} base render + harness preflight + atomic render gates + PNG width + PDF Zone1 boundary cases passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
