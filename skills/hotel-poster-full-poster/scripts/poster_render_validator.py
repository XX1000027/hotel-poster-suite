#!/usr/bin/env python3
"""Validate full-poster rules from browser-computed styles and rendered geometry."""

from __future__ import annotations

import argparse
import os
import hashlib
import html as html_module
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

from skill_gate_contract import render_rules as load_skill_render_rules
from skill_gate_contract import requires_zone1_opener


MAC_CHROME = pathlib.Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def node_path() -> pathlib.Path | None:
    """Resolve Node even when desktop hooks supply only the system PATH."""
    candidates = [os.environ.get("POSTER_NODE_PATH"), shutil.which("node"),
                  "/usr/local/bin/node", "/opt/homebrew/bin/node", "/usr/bin/node"]
    for value in candidates:
        if value:
            path = pathlib.Path(value).expanduser()
            if path.is_file() and os.access(path, os.X_OK):
                return path.resolve()
    return None


def load_json(path: pathlib.Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def user_authorized_two_line_rooms(plan: dict, content: dict) -> bool:
    """Honor source-bound user authorization; HTML markers cannot authorize it."""
    header = plan.get("preflight", {}).get("rooms_header", {})
    quote = str(header.get("user_quote", "")).strip()
    if header.get("layout") != "two-line" or header.get("source") != "user-current-turn" or not quote:
        return False
    if not any(r.get("source") == "user-current-turn" and r.get("scope") == "rooms.header" and r.get("quote") == quote for r in content.get("user_revisions", [])):
        return False
    modules = [m for m in plan.get("modules", []) if str(m.get("id", "")).startswith("rooms-")]
    properties = {"flex-direction", "align-items", "gap"}
    return bool(modules) and all(properties <= {o.get("property") for o in m.get("allowed_css_overrides", []) if o.get("selector") == ".room__header" and o.get("source") == "user-current-turn" and quote in str(o.get("reason", ""))} for m in modules)


def chrome_path() -> pathlib.Path | None:
    candidate = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if candidate:
        return pathlib.Path(candidate)
    return MAC_CHROME if MAC_CHROME.is_file() else None


def build_chrome_command(chrome: pathlib.Path, temp_path: pathlib.Path, profile_dir: pathlib.Path) -> list[str]:
    return [
        str(chrome), "--headless", "--disable-gpu", "--no-sandbox",
        f"--user-data-dir={profile_dir}",
        "--disable-background-networking", "--disable-component-update", "--disable-breakpad",
        "--disable-default-apps", "--disable-extensions",
        "--disable-sync", "--no-first-run", "--metrics-recording-only",
        "--allow-file-access-from-files", "--window-size=1000,1000", "--virtual-time-budget=1200", "--dump-dom",
        temp_path.resolve().as_uri(),
    ]


def write_report(report_path: pathlib.Path | None, payload: dict) -> None:
    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def diagnostic_failure(
    report_path: pathlib.Path | None,
    html_path: pathlib.Path,
    failure_kind: str,
    stage: str,
    message: str,
    **details,
) -> int:
    report = {
        "status": "failed",
        "failure_kind": failure_kind,
        "stage": stage,
        "errors": [{"rule": "render-runtime", "message": message}],
        "html": str(html_path),
        "validated_at_ns": time.time_ns(),
        "diagnostics": details,
    }
    write_report(report_path, report)
    print(f"[FAIL:{failure_kind}] {stage}: {message}", file=sys.stderr)
    return 2


ORIENTAL_COVERAGE_MODULES = ("package", "zone1", "zone2", "rooms", "notice")


def expected_oriental_modules(plan: dict) -> list[str]:
    """Use existing plan identities, not the output DOM or title visibility."""
    ids = [str(module.get("id", "")) for module in plan.get("modules", [])]
    copy_modules = (plan.get("integrity_contract") or {}).get("module_copy_contract") or {}
    return [name for name in ORIENTAL_COVERAGE_MODULES
            if name in copy_modules or any(value == name or value.startswith(name + "-") for value in ids)]


def oriental_coverage_errors(plan: dict, coverage: dict) -> list[str]:
    """Assess the browser evidence with the same planned scope as the probe."""
    expected = expected_oriental_modules(plan)
    errors = []
    for name in ORIENTAL_COVERAGE_MODULES:
        entry = coverage.get(name)
        if entry is None:
            if name in expected:
                errors.append(f"{name}: coverage missing")
            continue
        if not isinstance(entry, dict):
            errors.append(f"{name}: invalid coverage")
            continue
        total, passed = entry.get("total"), entry.get("passed")
        if type(total) is not int or type(passed) is not int or total < 0 or passed < 0:
            errors.append(f"{name}: invalid coverage counts")
        elif passed != total or (name in expected and total == 0):
            errors.append(f"{name}: incomplete coverage {passed}/{total}")
    return errors


def build_probe(plan: dict, contract: dict, gate_rules: list[dict]) -> str:
    stroke_references = {}
    modern_probe = pathlib.Path(__file__).with_name('modern_style_probe.js').read_text(encoding='utf-8')
    modern_composition_probe = pathlib.Path(__file__).with_name('modern_composition_probe.js').read_text(encoding='utf-8')
    stroke_probe = ''
    if any(rule.get('assert', {}).get('type') == 'oriental-panel-stroke' for rule in gate_rules):
        stroke_probe = pathlib.Path(__file__).with_name('package_stroke_probe.js').read_text(encoding='utf-8')
        # Reuse the harness's local CSS resolution; never maintain another list
        # of layout-specific classes or expected border values here.
        from poster_asset_harness import linked_stylesheet_paths
        for module in plan.get('modules', []):
            if module.get('package_family', {}).get('variant') != 'oriental':
                continue
            key = str(module.get('asset', ''))
            if key in stroke_references:
                continue
            try:
                asset = pathlib.Path(key)
                source = asset.read_text(encoding='utf-8')
                expected = module.get('asset_sha256')
                if expected and hashlib.sha256(asset.read_bytes()).hexdigest() != expected:
                    raise ValueError('selected asset differs from the frozen asset')
                def inline_stylesheet(match):
                    paths = linked_stylesheet_paths(match.group(0), asset)
                    if not paths:
                        raise ValueError('stroke reference requires a local stylesheet')
                    path = paths[0]
                    expected_css = module.get('linked_asset_sha256', {}).get(str(path))
                    if expected_css and hashlib.sha256(path.read_bytes()).hexdigest() != expected_css:
                        raise ValueError('linked stylesheet differs from the frozen asset')
                    return '<style>' + path.read_text(encoding='utf-8') + '</style>'
                source = re.sub(r'<link\b[^>]*\brel=[\"\']stylesheet[\"\'][^>]*>', inline_stylesheet, source, flags=re.I)
                stroke_references[key] = {'html': source}
            except (OSError, ValueError) as exc:
                stroke_references[key] = {'error': str(exc)}
    content_contract = plan.get("_content_contract", {})
    if not content_contract and plan.get("content_contract"):
        content_path = pathlib.Path(str(plan["content_contract"])).expanduser()
        if content_path.is_file():
            content_contract = load_json(content_path)
    from validate_integrity_contract import zone1_side_copy_plan_errors, required_default_copy
    carrier_errors = []
    if any(rule.get('assert', {}).get('type') == 'zone1-structure-closed' for rule in gate_rules) and any(str(m.get('id','')).startswith('zone1-') for m in plan.get('modules', [])):
        from poster_asset_harness import zone1_text_carriers
        expected_carriers, carrier_errors = zone1_text_carriers(plan, contract)
        if plan.get('preflight', {}).get('zone1', {}).get('text_carrier_selectors') != expected_carriers:
            carrier_errors.append('Zone1 text carriers differ from selected assets; rerun the existing freeze step')
    zone1_body_selectors, zone1_body_errors = [], []
    if plan.get('preflight', {}).get('poster_style', {}).get('id') == 'oriental' and any(str(m.get('id', '')).startswith('zone1-') for m in plan.get('modules', [])):
        from poster_asset_harness import zone1_text_carriers
        zone1_body_selectors, zone1_body_errors = zone1_text_carriers(plan, contract, body_only=True)
    payload = json.dumps(
        {
            "rooms_two_line_authorized": user_authorized_two_line_rooms(plan, content_contract),
            "rooms_group_uniform": user_authorized_two_line_rooms(plan, content_contract) and plan.get("preflight", {}).get("rooms_header", {}).get("name_size_policy") == "group-uniform",
            "states": plan.get("preflight", {}).get("module_titles", {}),
            "hero_english_opacity": next((o.get("value", .6) for m in plan.get("modules", []) if m.get("id") == "hero-html" for o in m.get("allowed_css_overrides", []) if o.get("selector") == ".hero[data-html-hero-layout] .highlight-en" and o.get("property") == "opacity" and o.get("authorization", {}).get("kind") == "user"), .6),
            "preflight": plan.get("preflight", {}),
            "module_ids": [module.get("id") for module in plan.get("modules", [])],
            "zone1_opener_required": requires_zone1_opener(plan),
            "oriental_expected_modules": expected_oriental_modules(plan),
            "module_assets": {module.get("id"): module.get("asset") for module in plan.get("modules", [])},
            "zone1_sections": [
                {"module_id": module.get("id"), "section_id": module.get("section_id")}
                for module in plan.get("modules", [])
                if str(module.get("id", "")).startswith("zone1-")
            ],
            "zone1_module_binding_required": bool((plan.get("preflight", {}).get("zone1", {}) or {}).get("module_section_binding_required")),
            "package_modules": [
                {
                    "id": module.get("id"),
                    "asset": module.get("asset"),
                    "package_group": module.get("package_group"),
                    "package_family": module.get("package_family", {}),
                    "allowed_css_overrides": module.get("allowed_css_overrides", []),
                }
                for module in plan.get("modules", [])
                if module.get("package_group")
            ],
            "contract": contract.get("module_titles", {}),
            "hero_topbar": contract.get("hero_topbar", {}),
            "zone1_opener": contract.get("zone1_opener", {}),
            "hero_soft_fade": contract.get("hero_soft_fade", {}),
            "module_boundaries": contract.get("module_boundaries", {}),
            "content_provenance": contract.get("content_provenance", {}),
            "default_body_font_isolation": contract.get("default_body_font_isolation", {}),
            "content_contract": content_contract,
            "zone1_body_selectors": zone1_body_selectors,
            "zone1_body_errors": zone1_body_errors,
            "zone1_side_copy_plan_errors": zone1_side_copy_plan_errors(plan, content_contract),
            "zone1_text_carrier_errors": carrier_errors,
            "integrity_contract": plan.get("integrity_contract", {}),
            "notice_required_default": required_default_copy('notice', ((plan.get('integrity_contract') or {}).get('module_copy_contract') or {}).get('notice', {})),
            "portrait_stack": next((rule["assert"] for rule in contract.get("rules", []) if rule.get("id") == "FP-PUBLIC-PORTRAIT-STACK-034"), {}),
            "gate_rules": gate_rules,
            "package_stroke_references": stroke_references,
        },
        ensure_ascii=False,
    ).replace("</", "<\\/")
    visual_roles_probe = pathlib.Path(__file__).with_name('visual_roles_probe.js').read_text(encoding='utf-8')
    odd_feature_checker = (pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-zone2-facilities/scripts/validate_odd_feature.js").read_text(encoding="utf-8")
    return f"""
<script id="full-poster-render-validator">
(async () => {{
  const cfg = {payload};
  {odd_feature_checker}
  {visual_roles_probe}
  if (document.readyState === 'loading') await new Promise(resolve => document.addEventListener('DOMContentLoaded', resolve, {{once:true}}));
  await document.fonts.ready;
  // Let DOMContentLoaded font continuations and scheduled fitting complete before measuring.
  await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  // A body-end probe can run before images finish loading. Wait once, bounded;
  // broken images still reach the measurement rule and fail with their source.
  await Promise.race([
    Promise.all([...document.images].map(img => img.complete ? Promise.resolve() :
      new Promise(resolve => {{ img.addEventListener('load', resolve, {{once:true}}); img.addEventListener('error', resolve, {{once:true}}); }}))),
    new Promise(resolve => setTimeout(resolve, 1000))
  ]);
  {stroke_probe}
  {modern_probe}
  {modern_composition_probe}
  const errors = [];
  const checks = [];
  const orientalCoverage = {{}};
  const modernPoster = Boolean(document.querySelector('.poster[data-style-variant="modern"]'));
  const orientalPoster = Boolean(document.querySelector('.poster[data-style-variant="oriental"]'));
  const style = orientalPoster && cfg.contract.oriental_style ? cfg.contract.oriental_style : cfg.contract.standard_style;
  const content = cfg.contract.standard_content;
  const near = (actual, expected, tolerance = 0.15) => Math.abs(parseFloat(actual) - expected) <= tolerance;
  const fail = (rule, message) => errors.push({{rule, message}});
  const rgb = value => {{
    const match = String(value).match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/);
    return match ? match.slice(1, 4).map(Number) : null;
  }};
  const hexRgb = value => {{
    const match = String(value).match(/^#([0-9a-f]{{2}})([0-9a-f]{{2}})([0-9a-f]{{2}})$/i);
    return match ? match.slice(1).map(part => parseInt(part, 16)) : null;
  }};
  const gradientStops = value => [...String(value).matchAll(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*([0-9.]+))?\s*\)\s*([0-9.]+)%/g)].map(match => ({{
    rgb: match.slice(1, 4).map(Number), alpha: match[4] === undefined ? 1 : Number(match[4]), position: Number(match[5])
  }}));
  const collectStrings = value => {{
    if (typeof value === 'string') return [value];
    if (Array.isArray(value)) return value.flatMap(collectStrings);
    if (value && typeof value === 'object') return Object.values(value).flatMap(collectStrings);
    return [];
  }};
  const normalizeCopy = value => String(value || '').normalize('NFKC')
    .replace(/[\s【】\\[\\]「」：:，,。；;（）()]/g, '');
  const resolveContractRef = reference => {{
    let current = cfg.content_contract;
    for (const key of String(reference || '').match(/[^.\[\]]+/g) || []) {{
      if (current === null || current === undefined || !(key in Object(current))) return undefined;
      current = current[key];
    }}
    return current;
  }};
  const fontContract = cfg.integrity_contract && cfg.integrity_contract.font_contract;
  if (fontContract && Object.keys(fontContract).length) {{
    const probes = {{module_title:'[data-module-title] h2', body:'.body-center-540,.facility__caption,.notice-list .content', room_name:'.room__name'}};
    for (const [role, allowed] of Object.entries(fontContract)) {{
      const nodes = [...document.querySelectorAll(probes[role] || '')];
      for (const node of nodes) {{
        const family = getComputedStyle(node).fontFamily.toLowerCase();
        if (!Array.isArray(allowed) || !allowed.some(name => family.includes(String(name).toLowerCase()))) {{
          fail('FP-INTEGRITY-CONTRACT-018', `${{role}} computed font-family is outside its frozen contract: ${{family}}`); break;
        }}
      }}
    }}
  }}
  if (modernPoster) validateModernStyle(fail, checks);
  if (modernPoster) validateModernComposition(fail, checks);
  for (const [moduleName, state] of Object.entries(modernPoster ? {{}} : cfg.states)) {{
    const nodes = [...document.querySelectorAll(`[data-module-title="${{moduleName}}"]`)];
    if (state === 'none') {{
      if (nodes.length) fail('FP-TITLE-STATE-001', `${{moduleName}} title state is none but ${{nodes.length}} title node exists`);
      continue;
    }}
    if (state !== 'standard') {{
      fail('FP-TITLE-STATE-001', `${{moduleName}} has unsupported title state ${{state}}`);
      continue;
    }}
    if (nodes.length !== 1) {{
      fail('FP-TITLE-DOM-002', `${{moduleName}} requires exactly one data-module-title node, found ${{nodes.length}}`);
      continue;
    }}
    const root = nodes[0];
    const cn = root.querySelector(':scope > h2');
    const en = root.querySelector(':scope > .section-title__en');
    if (!root.classList.contains('section-title') || !cn || !en) {{
      fail('FP-TITLE-DOM-002', `${{moduleName}} must use .section-title > h2 + .section-title__en`);
      continue;
    }}
    const oriental = cfg.preflight.poster_style && cfg.preflight.poster_style.id === 'oriental';
    const accentContract = cfg.contract.oriental_accent || {{}};
    const targetAccent = oriental && (accentContract.target_modules || []).includes(moduleName);
    const accents = [...root.querySelectorAll(':scope > .oriental-title-accent')];
    if (targetAccent) {{
      if (accents.length !== 1) {{
        fail('FP-ORIENTAL-TITLE-ACCENT-020', `${{moduleName}} requires exactly one canonical Oriental title accent`);
      }} else {{
        const accent = accents[0];
        const accentStyle = getComputedStyle(accent);
        const accentRect = accent.getBoundingClientRect();
        const rootRect = root.getBoundingClientRect();
        const stops = gradientStops(accentStyle.backgroundImage);
        const centered = Math.abs((accentRect.left + accentRect.width / 2) - (rootRect.left + rootRect.width / 2)) <= accentContract.center_tolerance_px;
        const solid = stops[0] && stops[0].rgb.every((value, index) => value === accentContract.solid_rgb[index]) && stops[0].alpha === 1;
        const transparent = stops[stops.length - 1] && stops[stops.length - 1].rgb.every((value, index) => value === accentContract.solid_rgb[index]) && stops[stops.length - 1].alpha === 0;
        const topToBottom = String(accentStyle.backgroundImage).startsWith('linear-gradient(');
        if (!near(accentRect.width, accentContract.width_px) || !near(accentRect.height, accentContract.height_px) || !near(accentRect.top - rootRect.top, accentContract.top_px) || !centered || !topToBottom || !solid || !transparent || accentStyle.zIndex !== '0' || getComputedStyle(cn).zIndex !== '1')
          fail('FP-ORIENTAL-TITLE-ACCENT-020', `${{moduleName}} Oriental title accent geometry, gradient, center or layer differs from the canonical component`);
      }}
    }} else if (accents.length) {{
      fail('FP-ORIENTAL-TITLE-ACCENT-020', `${{moduleName}} must not render an Oriental title accent`);
    }}
    const before = getComputedStyle(cn, '::before').content;
    const after = getComputedStyle(cn, '::after').content;
    if (targetAccent && (!before.includes('[') || !after.includes(']')))
      fail('FP-ORIENTAL-TITLE-BRACKETS-021', `${{moduleName}} Oriental module title must render canonical ASCII square brackets`);
    if (!targetAccent && (before.includes('[') || after.includes(']')))
      fail('FP-ORIENTAL-TITLE-BRACKETS-021', `${{moduleName}} non-Oriental module title must not inherit Oriental brackets`);
    const expectedCopy = content[moduleName];
    if (expectedCopy && (cn.textContent.trim() !== expectedCopy.cn || en.textContent.trim() !== expectedCopy.en)) {{
      fail('FP-TITLE-DOM-002', `${{moduleName}} title copy differs from the canonical contract`);
    }}
    const rootStyle = getComputedStyle(root);
    const cnStyle = getComputedStyle(cn);
    const enStyle = getComputedStyle(en);
    if (rootStyle.textAlign !== style.container_text_align || !near(rootStyle.marginBottom, style.container_margin_bottom_px))
      fail('FP-TITLE-STYLE-003', `${{moduleName}} title container alignment or bottom spacing differs`);
    if (!near(cnStyle.fontSize, style.cn_font_size_px) || !near(cnStyle.lineHeight, style.cn_line_height_px) || cnStyle.fontWeight !== style.cn_font_weight || !near(cnStyle.letterSpacing, style.cn_letter_spacing_px) || cnStyle.whiteSpace !== style.cn_white_space)
      fail('FP-TITLE-STYLE-003', `${{moduleName}} Chinese title computed typography differs`);
    if (Array.isArray(style.cn_font_family_any) && !style.cn_font_family_any.some(name => cnStyle.fontFamily.toLowerCase().includes(String(name).toLowerCase())))
      fail('FP-SINGLE-STORE-TITLE-FONT-025', `${{moduleName}} Chinese module title uses the wrong single-store font family`);
    const actualRgb = rgb(enStyle.color);
    const familyOk = style.en_font_family_any.some(name => enStyle.fontFamily.toLowerCase().includes(name.toLowerCase()));
    const colorOk = actualRgb && actualRgb.every((value, index) => value === style.en_color_rgb[index]);
    if (!near(enStyle.marginTop, style.en_margin_top_px) || !near(enStyle.fontSize, style.en_font_size_px) || !near(enStyle.lineHeight, style.en_line_height_px) || enStyle.fontWeight !== style.en_font_weight || !near(enStyle.letterSpacing, style.en_letter_spacing_px) || enStyle.textTransform !== style.en_text_transform || enStyle.textAlign !== style.en_text_align || !familyOk || !colorOk)
      fail('FP-TITLE-STYLE-003', `${{moduleName}} English subtitle computed typography differs`);
    if (cn.scrollWidth > cn.clientWidth + 1 || en.scrollWidth > en.clientWidth + 1)
      fail('FP-TITLE-STYLE-003', `${{moduleName}} module title visibly overflows its box`);
    checks.push(`${{moduleName}} module title computed style checked`);
  }}
  const posterStyleId = String((cfg.preflight.poster_style && cfg.preflight.poster_style.id) || 'default');
  if (posterStyleId === String((cfg.default_body_font_isolation || {{}}).allowed_poster_style || 'default')) {{
    const isolation = cfg.default_body_font_isolation || {{}};
    const forbidden = isolation.forbidden_font_family_fragments || [];
    const bodyNodes = isolation.selector ? [...document.querySelectorAll(isolation.selector)] : [];
    for (const node of bodyNodes) {{
      const nodeStyle = getComputedStyle(node);
      if (nodeStyle.display === 'none' || nodeStyle.visibility === 'hidden' || Number(nodeStyle.opacity) <= 0 || !node.getClientRects().length) continue;
      const family = nodeStyle.fontFamily;
      if (forbidden.some(fragment => family.toLowerCase().includes(String(fragment).toLowerCase()))) {{
        fail('FP-DEFAULT-BODY-FONT-ISOLATION-030', `default body font isolation failed for ${{node.className || node.tagName}}: ${{family}}`);
        break;
      }}
    }}
    checks.push('default body font isolation checked');
  }}
  if (cfg.preflight.poster_style && cfg.preflight.poster_style.id === 'oriental') {{
    const orientalRoot = document.querySelector('.poster[data-style-variant="oriental"]');
    if (!orientalRoot)
      fail('FP-ORIENTAL-TITLE-ACCENT-020', 'Oriental poster root must declare data-style-variant="oriental"');
    if (orientalRoot) for (const bracketTitle of orientalRoot.querySelectorAll('.opener__name[data-oriental-title], .section-title[data-module-title] > h2')) {{
      for (const pseudo of ['::before', '::after']) {{
        const bs = getComputedStyle(bracketTitle, pseudo);
        if (bs.position !== 'relative' || !near(bs.top, -0.06 * parseFloat(bs.fontSize), .1) || !near(bs.marginLeft, 0, .01) || !near(bs.marginRight, 0, .01))
          fail('FP-ORIENTAL-TITLE-BRACKETS-021', `Oriental bracket geometry differs for ${{bracketTitle.textContent}} ${{pseudo}}: expected -0.06em and zero side margins`);
      }}
    }}
    if (orientalRoot && (cfg.oriental_expected_modules.includes('notice') || orientalRoot.querySelector('.notice-list'))) {{
      for (const noticeText of orientalRoot.querySelectorAll('.notice-list .tag, .notice-list .content')) {{
        const style = getComputedStyle(noticeText);
        const primary = style.fontFamily.split(',')[0].replace(/["']/g, '').trim();
        const isLabel = noticeText.classList.contains('tag');
        const expected = isLabel ? '136,113,106' : '93,69,62';
        const actual = rgb(style.color);
        if (primary !== 'PingFang SC' || !actual || actual.join(',') !== expected)
          fail('FP-ORIENTAL-MODULE-COVERAGE-026', `Notice ${{noticeText.textContent}} must use PingFang SC and its canonical role color`);
      }}
      const noticeTag = orientalRoot.querySelector('.notice-list .tag');
      const noticeContent = orientalRoot.querySelector('.notice-list .content');
      const tagRgb = noticeTag && rgb(getComputedStyle(noticeTag).color);
      const contentRgb = noticeContent && rgb(getComputedStyle(noticeContent).color);
      if (!tagRgb || tagRgb.join(',') !== '136,113,106')
        fail('FP-ORIENTAL-MODULE-COVERAGE-026', 'Oriental notice labels must compute to #88716A');
      if (!contentRgb || contentRgb.join(',') !== '93,69,62')
        fail('FP-ORIENTAL-MODULE-COVERAGE-026', 'Oriental notice content must compute to #5D453E');
    }}
    if (orientalRoot) {{
      const theme = cfg.contract.oriental_theme || {{}};
      const rootStyle = getComputedStyle(orientalRoot);
      for (const [name, value] of Object.entries(theme.required_variables || {{}}))
        if (rootStyle.getPropertyValue(name).trim().toLowerCase() !== value)
          fail('FP-ORIENTAL-THEME-022', `Oriental theme token ${{name}} differs from the canonical value`);
    }}
    if (document.querySelector('[data-module-title="zone1"] .oriental-title-accent, [data-zone1-style-variant] .oriental-title-accent'))
      fail('FP-ORIENTAL-TITLE-ACCENT-020', 'Zone1 must not use the Oriental module-title accent');
    if (orientalRoot) {{
      const sky = style => style.fontFamily.toLowerCase().includes('sky heart') || style.fontFamily.toLowerCase().includes('sky_heart');
      const colorIs = (style, expected) => {{ const value = rgb(style.color); return value && value.join(',') === expected; }};
      const record = (name, units, predicate) => {{
        let passed = 0;
        for (const unit of units) if (predicate(unit)) passed += 1;
        orientalCoverage[name] = {{passed, total: units.length}};
        if (!units.length && !cfg.oriental_expected_modules.includes(name)) {{
          orientalCoverage[name].status = 'not-applicable';
          return;
        }}
        if (!units.length || passed !== units.length)
          fail('FP-ORIENTAL-MODULE-COVERAGE-026', `${{name}} Oriental coverage ${{passed}}/${{units.length}}`);
      }};
      record('package', [...orientalRoot.querySelectorAll('.package-section [data-package-group]')], unit =>
        unit.classList.contains('oriental-package') && unit.querySelector('[data-oriental-role="price-room-copy"]') && unit.querySelector('[data-oriental-role="benefit-body"]') && unit.querySelector('[data-oriental-role="rule-body"]'));
      for (const error of cfg.zone1_body_errors || []) fail('FP-ORIENTAL-MODULE-COVERAGE-026', error);
      record('zone1', [...orientalRoot.querySelectorAll('[data-zone1-section-id]')], unit => {{
        const bodies = [...new Set((cfg.zone1_body_selectors || []).flatMap(selector => [...document.querySelectorAll(selector)]))].filter(body => body.closest('[data-zone1-section-id]') === unit);
        const source = (cfg.content_contract.zone1?.sections || []).find(section => String(section.id) === unit.dataset.zone1SectionId);
        if (!source || !Object.prototype.hasOwnProperty.call(source, 'body')) return false;
        const hasSourceBody = String(source.body || '').trim().length > 0;
        if (!hasSourceBody) return bodies.every(body => !body.textContent.trim());
        return bodies.length > 0 && bodies.every(body => {{ const s = getComputedStyle(body); return body.textContent.trim() && sky(s) && near(s.fontSize,24) && near(s.lineHeight,38.4) && colorIs(s,'93,69,62'); }});
      }});
      record('zone2', [...orientalRoot.querySelectorAll('.zone2 [data-zone2-item-id]')], unit => {{
        const bodies = [...unit.querySelectorAll('.zone2-copy,.grp .right .body,.pa-style5__body[data-zone2-body]')];
        if (!bodies.length) return unit.dataset.zone2BodyRequired !== 'true';
        return bodies.every(body => {{
          const s = getComputedStyle(body);
          const widthRequired = body.matches('.zone2-copy');
          return sky(s) && near(s.fontSize,24) && near(s.lineHeight,38.4) &&
            (!widthRequired || near(s.width,540)) && colorIs(s,'93,69,62');
        }});
      }});
      record('rooms', [...orientalRoot.querySelectorAll('.rooms .room,.rooms .oriental-room')], unit => {{
        const header = unit.querySelector(':scope > .room__header,:scope > .oriental-room__header');
        const photos = unit.querySelector(':scope > .room__photos');
        if (!header || !photos) return false;
        const h = header.getBoundingClientRect(), p = photos.getBoundingClientRect();
        const s = getComputedStyle(header);
        return near(h.left,p.left,.5) && near(h.right,p.right,.5) && near(h.width,p.width,.5) &&
          near(h.width,710,.5) && near(h.height,72,.5) && rgb(s.backgroundColor)?.join(',') === '37,21,10';
      }});
      record('notice', [...orientalRoot.querySelectorAll('.notice-list')], unit => {{
        if (!orientalRoot.hasAttribute('data-oriental-notice-asset') && !unit.closest('[data-oriental-notice-asset]')) return false;
        const tags = [...unit.querySelectorAll('.tag')], bodies = [...unit.querySelectorAll('.content')];
        return tags.length > 0 && bodies.length > 0 && tags.every(node => colorIs(getComputedStyle(node),'136,113,106')) && bodies.every(node => colorIs(getComputedStyle(node),'93,69,62'));
      }});
      checks.push(`Oriental coverage package ${{orientalCoverage.package?.passed || 0}}/${{orientalCoverage.package?.total || 0}}, Zone1 ${{orientalCoverage.zone1?.passed || 0}}/${{orientalCoverage.zone1?.total || 0}}, Zone2 ${{orientalCoverage.zone2?.passed || 0}}/${{orientalCoverage.zone2?.total || 0}}, Rooms ${{orientalCoverage.rooms?.passed || 0}}/${{orientalCoverage.rooms?.total || 0}}, Notice ${{orientalCoverage.notice?.passed || 0}}/${{orientalCoverage.notice?.total || 0}}`);
    }}
  }}
  if (cfg.content_contract && Object.keys(cfg.content_contract).length) {{
    const provenanceRoot = document.querySelector(cfg.content_provenance.selector || '.poster');
    if (!provenanceRoot) {{
      fail('FP-CONTENT-PROVENANCE-016', 'content provenance root is missing');
    }} else {{
      const canonical = Object.values(cfg.contract.standard_content || {{}}).flatMap(collectStrings);
      const planned = [
        cfg.preflight.hero_topbar && cfg.preflight.hero_topbar.address,
        cfg.preflight.zone1 && cfg.preflight.zone1.opener_title && cfg.preflight.zone1.opener_title.source,
        ...((cfg.preflight.zone1 && cfg.preflight.zone1.opener_title && cfg.preflight.zone1.opener_title.display_lines) || []),
      ];
      const sources = [
        ...collectStrings(cfg.content_contract),
        ...canonical,
        ...(cfg.content_provenance.allowed_literals || []),
        ...planned,
      ].map(normalizeCopy).filter(Boolean);
      const walker = document.createTreeWalker(provenanceRoot, NodeFilter.SHOW_TEXT);
      const checkedSideLabels = new Set();
      let textNode = walker.nextNode();
      while (textNode) {{
        const owner = textNode.parentElement;
        const sideLabel = owner?.closest('.oriental-s1 .side__title');
        if (sideLabel && checkedSideLabels.has(sideLabel)) {{ textNode = walker.nextNode(); continue; }}
        if (sideLabel) checkedSideLabels.add(sideLabel);
        const value = normalizeCopy(sideLabel ? sideLabel.textContent : textNode.nodeValue);
        const computed = owner && getComputedStyle(owner);
        const visible = Boolean(value && owner && !['SCRIPT','STYLE'].includes(owner.tagName) &&
          computed.display !== 'none' && computed.visibility !== 'hidden' &&
          Number(computed.opacity) > 0 && owner.getClientRects().length);
        // Per-module structural labels are already frozen in the integrity
        // contract. Honor them only inside their owning module, not globally.
        const copyModule = owner && owner.closest('[data-copy-module]')?.getAttribute('data-copy-module');
        const moduleCopy = (cfg.integrity_contract.module_copy_contract || {{}})[copyModule];
        const noticeContent = copyModule === 'notice' && owner.closest('.notice-list .item .content');
        const defaultText = normalizeCopy(cfg.notice_required_default);
        const wholeNotice = normalizeCopy(noticeContent?.textContent || '');
        const remainder = defaultText ? wholeNotice.replace(defaultText, '') : wholeNotice;
        const defaultMatch = noticeContent && defaultText && wholeNotice.includes(defaultText) &&
          (!remainder || (moduleCopy?.source_literals || []).map(normalizeCopy).join('').includes(remainder));
        const structuralMatch = (moduleCopy?.structural_literals || []).some(label => normalizeCopy(label) === value);
        const semanticMatch = sideLabel && copyModule === 'zone1' && !cfg.zone1_side_copy_plan_errors.length && (moduleCopy?.semantic_side_labels || []).some(label =>
          label.section_id === sideLabel.closest('[data-zone1-section-id]')?.dataset.zone1SectionId &&
          sideLabel.closest('.side')?.classList.contains('side--' + label.side) && normalizeCopy(label.text) === value && label.source_quote && label.reason);
        // A declared module owns its approved effective copy, including later
        // user amendments. Do not borrow another module's source pool.
        const sourceMatch = (moduleCopy ? (moduleCopy.source_literals || []).map(normalizeCopy) : sources).some(source => source.includes(value));
        if (visible && !defaultMatch && !structuralMatch && !semanticMatch && !sourceMatch) {{
          fail('FP-CONTENT-PROVENANCE-016', `uncontracted visible copy: ${{String(sideLabel ? sideLabel.textContent : textNode.nodeValue).trim().slice(0, 40)}}`);
          // Report every unbound visible node in one run.
        }}
        textNode = walker.nextNode();
      }}
      checks.push('visible copy provenance checked');
    }}
  }}
  const moduleEntries = [
    ['package', '.package-section'],
    ['public', '.public-section'],
    ['rooms', '.rooms-section'],
    ['notice', '.notice-section'],
  ];
  const moduleEntryNodes = {{}};
  for (const [moduleName, selector] of (modernPoster ? [] : moduleEntries)) {{
    const nodes = [...document.querySelectorAll(selector)];
    if (nodes.length !== 1) {{
      fail('FP-MODULE-SPACING-012', `${{moduleName}} requires exactly one real module entry ${{selector}}, found ${{nodes.length}}`);
      continue;
    }}
    const node = nodes[0];
    moduleEntryNodes[moduleName] = node;
    const computed = getComputedStyle(node);
    if (!near(computed.paddingTop, 100))
      fail('FP-MODULE-SPACING-012', `${{moduleName}} entry computed padding-top must be 100px, got ${{computed.paddingTop}}`);
    const hasRealContent = Boolean((node.textContent || '').trim() || node.querySelector('img,[data-bg],.compact-card,.notice-list'));
    if (!hasRealContent)
      fail('FP-MODULE-SPACING-012', `${{moduleName}} entry is an empty spacer; spacing must belong to the real module root`);
    checks.push(`${{moduleName}} real entry and computed top spacing checked`);
  }}
  const boundaryPlan = cfg.preflight.module_boundary_validation;
  if (!modernPoster && boundaryPlan && boundaryPlan.enabled === true) {{
    const boundaryCfg = cfg.module_boundaries || {{}};
    const expectedGap = Number(boundaryPlan.target_gap_px);
    const tolerance = Number(boundaryCfg.tolerance_px ?? .5);
    const boundaryEntries = [
      ['hero-package', moduleEntryNodes.package],
      ['package-public', moduleEntryNodes.public],
      ['public-rooms', moduleEntryNodes.rooms],
      ['rooms-notice', moduleEntryNodes.notice],
    ];
    const requiredIds = boundaryCfg.required_ids || [];
    const isVisibleBox = node => {{
      const rect = node.getBoundingClientRect();
      const style = getComputedStyle(node);
      return style.display !== 'none' && style.visibility !== 'hidden' && Number(style.opacity) > 0 && rect.width > 0 && rect.height > 0;
    }};
    const hasVisiblePaint = node => {{
      if (!isVisibleBox(node)) return false;
      const style = getComputedStyle(node);
      const ownText = [...node.childNodes].some(child => child.nodeType === Node.TEXT_NODE && (child.nodeValue || '').trim());
      const alphaMatch = String(style.backgroundColor).match(/rgba?\\([^)]*(?:,\\s*([0-9.]+))?\\)$/);
      const backgroundAlpha = alphaMatch && alphaMatch[1] !== undefined ? Number(alphaMatch[1]) : 1;
      const paintedBackground = style.backgroundImage !== 'none' || (style.backgroundColor !== 'rgba(0, 0, 0, 0)' && backgroundAlpha > 0);
      const paintedBorder = ['Top','Right','Bottom','Left'].some(side => parseFloat(style[`border${{side}}Width`]) > 0 && style[`border${{side}}Style`] !== 'none');
      return ownText || paintedBackground || paintedBorder || node.matches('img,video,svg,canvas,[data-bg]');
    }};
    const paintedDescendants = root => [root, ...root.querySelectorAll('*')].filter(hasVisiblePaint);
    // Descendants can extend beyond a clipping container (e.g. a cropped Hero
    // photograph).  Their unpainted overflow must not change a visible gap.
    const visibleVerticalBounds = (node, root) => {{
      let top = node.getBoundingClientRect().top, bottom = node.getBoundingClientRect().bottom;
      for (let parent = node.parentElement; parent; parent = parent.parentElement) {{
        const style = getComputedStyle(parent);
        if (['hidden', 'clip', 'scroll', 'auto'].includes(style.overflowY)) {{
          const rect = parent.getBoundingClientRect();
          top = Math.max(top, rect.top); bottom = Math.min(bottom, rect.bottom);
        }}
        if (parent === root) break;
      }}
      return bottom > top ? {{top, bottom}} : null;
    }};
    const previousVisualBottom = entry => {{
      const previous = entry && entry.previousElementSibling;
      if (!previous) return null;
      const painted = paintedDescendants(previous);
      if (!painted.length) return previous.getBoundingClientRect().bottom;
      const bounds = painted.map(node => visibleVerticalBounds(node, previous)).filter(Boolean);
      return bounds.length ? Math.max(...bounds.map(box => box.bottom)) : previous.getBoundingClientRect().bottom;
    }};
    const firstContentTop = entry => {{
      const painted = paintedDescendants(entry);
      if (!painted.length) return entry.getBoundingClientRect().top;
      const bounds = painted.map(node => visibleVerticalBounds(node, entry)).filter(Boolean);
      return bounds.length ? Math.min(...bounds.map(box => box.top)) : entry.getBoundingClientRect().top;
    }};
    if (!near(expectedGap, Number(boundaryCfg.target_gap_px), tolerance))
      fail('FP-MODULE-BOUNDARY-GAP-014', `preflight target gap must equal contract ${{boundaryCfg.target_gap_px}}px`);
    for (const [boundaryId, entry] of boundaryEntries) {{
      if (!requiredIds.includes(boundaryId)) {{
        fail('FP-MODULE-BOUNDARY-GAP-014', `contract is missing required boundary ${{boundaryId}}`);
        continue;
      }}
      if (!entry) continue;
      const heroScope = cfg.content_contract && cfg.content_contract.hero;
      const explicitlyOmittedHero = heroScope && ['omitted', 'prompt-only'].includes(heroScope.render_mode) &&
        String(heroScope.reason || '').trim() &&
        !(cfg.module_ids || []).some(id => /^hero(?:-|$)/.test(String(id))) &&
        !document.querySelector('.hero,[data-copy-module="hero"]');
      if (boundaryId === 'hero-package' && explicitlyOmittedHero && !entry.previousElementSibling) {{
        checks.push('hero-package not-applicable: explicitly omitted Hero; package top-spacing remains checked');
        continue;
      }}
      const fromBottom = previousVisualBottom(entry);
      const toTop = firstContentTop(entry);
      if (fromBottom === null) {{
        fail('FP-MODULE-BOUNDARY-GAP-014', `${{boundaryId}} has no preceding real module`);
        continue;
      }}
      const actualGap = toTop - fromBottom;
      if (!near(actualGap, expectedGap, tolerance))
        fail('FP-MODULE-BOUNDARY-GAP-014', `${{boundaryId}} visible gap must be exactly ${{expectedGap}}px; got ${{actualGap.toFixed(2)}}px (check duplicated tail margin/padding)`);
      else
        checks.push(`${{boundaryId}} visible boundary gap checked`);
    }}
  }}
  const zone1 = document.querySelector('.gongqu-section, .zone1, [data-zone1]');
  if (cfg.states.zone1 === 'none' && zone1) {{
    if (zone1.querySelector('.section-title__en, [data-module-title="zone1"]') || /\b(?:ZONE\s*1|HOTEL\s+INTRO|ABOUT\s+HOTEL)\b/i.test(zone1.textContent))
      fail('FP-ZONE1-NO-EN-004', 'Zone1 contains a generic English module subtitle');
  }}
  if (cfg.module_ids.includes('hero-topbar')) {{
    const topbar = document.querySelector(cfg.hero_topbar.container_selector);
    const addr = document.querySelector(cfg.hero_topbar.address_selector);
    const logoOnly = cfg.preflight.hero_html?.layout_id === 'html-hero-06' &&
      cfg.preflight.hero_topbar?.mode === 'logo-only' && !cfg.preflight.hero_topbar?.address;
    if (logoOnly) {{
      if (!topbar || !topbar.querySelector('.hero__logo') || addr)
        fail('FP-HERO-TOPBAR-008', 'Layout06 logo-only topbar requires its logo and no address node');
      else checks.push('Layout06 declared logo-only topbar checked');
    }} else if (!topbar || !addr) {{
      fail('FP-HERO-TOPBAR-008', 'Hero topbar or address node is missing');
    }} else {{
      const expected = cfg.preflight.hero_topbar && cfg.preflight.hero_topbar.address;
      const addrStyle = getComputedStyle(addr);
      const actualRgb = rgb(addrStyle.color);
      const layoutId = String((cfg.preflight.hero_topbar && cfg.preflight.hero_topbar.layout_id) || '');
      const addressPattern = cfg.preflight.hero_html?.layout_id === "html-hero-05" ? "^[^「」()]+·[^「」()]+$" : (cfg.hero_topbar.address_patterns_by_layout || {{}})[layoutId] || cfg.hero_topbar.address_pattern;
      const expectedColor = (cfg.hero_topbar.color_rgb_by_layout || {{}})[layoutId] || cfg.hero_topbar.color_rgb;
      const pattern = new RegExp(addressPattern);
      const colorOk = actualRgb && actualRgb.every((value, index) => value === expectedColor[index]);
      if (!expected || addr.textContent.trim() !== expected || !pattern.test(addr.textContent.trim()))
        fail('FP-HERO-TOPBAR-008', 'Hero address copy must exactly match the frozen layout-specific value');
      if (!near(addrStyle.fontSize, cfg.hero_topbar.font_size_px) || !near(addrStyle.lineHeight, cfg.hero_topbar.line_height_px) || addrStyle.fontWeight !== cfg.hero_topbar.font_weight || !colorOk || !near(addrStyle.opacity, cfg.hero_topbar.opacity) || addrStyle.textShadow !== cfg.hero_topbar.text_shadow || addrStyle.filter !== cfg.hero_topbar.filter)
        fail('FP-HERO-TOPBAR-008', 'Hero address computed typography differs from the locked contract');
      checks.push('hero topbar copy and computed style checked');
    }}

    const fadePlan = cfg.preflight.hero_fade;
    if (!fadePlan) {{
      fail('FP-HERO-FADE-010', 'Hero fade preflight decision is missing');
    }} else if (fadePlan.state === 'enabled') {{
      const hero = document.querySelector('.hero');
      const poster = document.querySelector('.poster');
      if (!hero || !poster) {{
        fail('FP-HERO-FADE-010', 'Hero or poster node is missing');
      }} else {{
        const fadeStyle = getComputedStyle(hero, '::after');
        const posterRgb = rgb(getComputedStyle(poster).backgroundColor);
        const expectedRgb = hexRgb(fadePlan.poster_ground);
        const actualStops = gradientStops(fadeStyle.backgroundImage);
        const expectedStops = cfg.hero_soft_fade.alpha_stops;
        const stopsOk = actualStops.length === expectedStops.length && actualStops.every((stop, index) => {{
          const expectedStop = expectedStops[index];
          return expectedRgb && stop.rgb.every((value, channel) => value === expectedRgb[channel]) && near(stop.position, expectedStop[0], .11) && near(stop.alpha, expectedStop[1], .011);
        }});
        if (!near(fadeStyle.height, fadePlan.height_px) || fadePlan.height_px < cfg.hero_soft_fade.height_min_px || fadePlan.height_px > cfg.hero_soft_fade.height_max_px)
          fail('FP-HERO-FADE-010', 'Hero fade computed height is outside the frozen contract');
        if (!expectedRgb || !posterRgb || !posterRgb.every((value, index) => value === expectedRgb[index]))
          fail('FP-HERO-FADE-010', 'Hero fade poster_ground does not match the computed poster background');
        if (!stopsOk)
          fail('FP-HERO-FADE-010', 'Hero fade does not use the approved smoothstep-v1 color stops');
        checks.push('hero soft fade computed curve and endpoint checked');
      }}
    }} else if (fadePlan.state !== 'disabled') {{
      fail('FP-HERO-FADE-010', 'Hero fade state is unsupported');
    }}
  }}

  if (cfg.zone1_opener_required) {{
    const openerCfg = cfg.preflight.zone1 || {{}};
    const titleCfg = openerCfg.opener_title || {{}};
    const allDeclaredNodes = [...document.querySelectorAll('[data-opener-title-mode]')];
    const nodes = [...document.querySelectorAll(cfg.zone1_opener.selector)];
    if (allDeclaredNodes.some(node => !node.classList.contains(cfg.zone1_opener.canonical_class)))
      fail('FP-ZONE1-OPENER-009', 'Every declared Zone1 opener must expose the canonical .opener__name class');
    if (nodes.length !== 1) {{
      fail('FP-ZONE1-OPENER-009', `Zone1 requires exactly one opener title node, found ${{nodes.length}}`);
    }} else {{
      const title = nodes[0];
      const titleStyle = getComputedStyle(title);
      const titleRect = title.getBoundingClientRect();
      const posterRect = (title.closest('.poster') || document.body).getBoundingClientRect();
      const breaks = title.querySelectorAll('br').length;
      const blockSpans = [...title.children].filter(node => node.tagName === 'SPAN' && getComputedStyle(node).display === 'block');
      const semanticLineCount = breaks ? breaks + 1 : blockSpans.length;
      const mode = title.getAttribute('data-opener-title-mode');
      const source = title.getAttribute('data-opener-title-source');
      const contentModel = title.getAttribute('data-opener-content-model');
      const childElements = [...title.children];
      const sourceCompact = String(source || '').replace(/\s+/g, '');
      const renderedCompact = String(title.textContent || '').replace(/\s+/g, '');
      const hasInvisibleCompensation = /[\\u00a0\\u2000-\\u200f\\u2028-\\u202f\\u205f\\u2060\\u3000\\ufeff]/.test(title.textContent || '');
      if (mode !== openerCfg.opener_title_mode || source !== titleCfg.source)
        fail('FP-ZONE1-OPENER-009', 'Zone1 opener mode/source differs from the frozen plan');
      if (contentModel !== 'canonical-text-v1')
        fail('FP-ZONE1-OPENER-009', 'Zone1 opener must expose the canonical text-only content model');
      if (sourceCompact !== renderedCompact || hasInvisibleCompensation)
        fail('FP-ZONE1-OPENER-009', 'Zone1 opener must reproduce its source without invisible-character compensation');
      if ((mode === 'single' && childElements.length !== 0) ||
          (mode === 'semantic-two-line' && (childElements.length !== 1 || childElements[0].tagName !== 'BR')))
        fail('FP-ZONE1-OPENER-009', 'Zone1 opener forbids spacer or decorative child elements; semantic two-line mode allows one BR only');
      if ((mode === 'single' && semanticLineCount > 1) || (mode === 'semantic-two-line' && semanticLineCount !== 2))
        fail('FP-ZONE1-OPENER-009', 'Zone1 opener line structure differs from its declared mode');
      // FP-ZONE1-OPENER-009 owns the retired Oriental bracket rule too.
      const hasSourceParentheses = /\([^()]*\)|（[^（）]*）/.test(source || '');
      const isOrientalOpener = cfg.preflight.poster_style && cfg.preflight.poster_style.id === 'oriental';
      const openerBefore = getComputedStyle(title, '::before').content.replace(/^['"]|['"]$/g, '');
      const openerAfter = getComputedStyle(title, '::after').content.replace(/^['"]|['"]$/g, '');
      if (isOrientalOpener) {{
        if (hasSourceParentheses) {{
          if (/[\[\]【】]/.test(openerBefore + openerAfter) || title.hasAttribute('data-oriental-title'))
            fail('FP-ZONE1-OPENER-009', 'Oriental opener with source parentheses must omit decorative square brackets and data-oriental-title');
        }} else if (!title.hasAttribute('data-oriental-title') || openerBefore !== '[' || openerAfter !== ']') {{
          fail('FP-ZONE1-OPENER-009', 'Oriental opener without source parentheses must retain canonical square brackets');
        }}
      }}
      const parenthetical = source && source.match(/^(.*?)([（(][^）)]*[）)])\s*$/);
      if (parenthetical) {{
        const renderedLines = blockSpans.length === 2
          ? blockSpans.map(line => line.textContent.replace(/\s+/g, ''))
          : title.innerHTML.split(/<br\s*\/?\s*>/i).map(line => line.replace(/<[^>]+>/g, '').replace(/\s+/g, ''));
        const expectedLines = [parenthetical[1], parenthetical[2]].map(line => line.replace(/\s+/g, ''));
        if (mode !== 'semantic-two-line' || renderedLines.length !== 2 || renderedLines.some((line, index) => line !== expectedLines[index]))
          fail('FP-ZONE1-OPENER-009', 'Trailing parenthetical suffix must be the intact second line while ｜/| remains visible on line one');
      }}
      if (mode === 'semantic-two-line' && !near(titleStyle.lineHeight, parseFloat(titleStyle.fontSize) * cfg.zone1_opener.semantic_two_line_height_ratio, .1))
        fail('FP-ZONE1-OPENER-009', 'Two-line opener line-height must be 1.2 times its computed font size');
      if (!near(titleStyle.fontSize, titleCfg.font_size_px) || titleStyle.fontWeight !== (modernPoster ? "600" : cfg.zone1_opener.font_weight))
        fail('FP-ZONE1-OPENER-009', 'Zone1 opener computed font size or weight differs from the frozen plan');
      if (mode === 'single' && near(titleStyle.fontSize, cfg.zone1_opener.default_font_size_px) && titleStyle.whiteSpace !== 'nowrap')
        fail('FP-ZONE1-OPENER-009', 'Single-line Zone1 opener must use nowrap');
      if (titleStyle.textAlign !== 'center')
        fail('FP-ZONE1-OPENER-009', 'Zone1 opener must use computed text-align:center');
      if (titleRect.width > cfg.zone1_opener.max_width_px + 1 || title.scrollWidth > title.clientWidth + 1)
        fail('FP-ZONE1-OPENER-009', 'Zone1 opener exceeds its 710px content frame');
      const componentCenterOffset = Math.abs((titleRect.left + titleRect.width / 2) - (posterRect.left + posterRect.width / 2));
      if (componentCenterOffset > cfg.zone1_opener.center_tolerance_px)
        fail('FP-ZONE1-OPENER-009', 'Zone1 opener component box is not centered; offset=' + componentCenterOffset.toFixed(2) + 'px; title=' + [titleRect.left,titleRect.width].map(value => value.toFixed(2)).join('/') + '; poster=' + [posterRect.left,posterRect.width].map(value => value.toFixed(2)).join('/'));
      const openerRoot = title.closest('.zone1-opener,.heading');
      const address = openerRoot && openerRoot.querySelector(cfg.zone1_opener.address_selector || '.heading__addr');
      if (address) {{
        if (!near(getComputedStyle(address).fontSize, cfg.zone1_opener.address_font_size_px))
          fail('FP-ZONE1-OPENER-009', 'Zone1 opener address must retain the canonical 24px size');
        const firstContent = openerRoot.nextElementSibling;
        if (!firstContent) {{
          fail('FP-ZONE1-OPENER-SPACING-028', 'Zone1 opener address requires a following narrative content sibling');
        }} else {{
          const addressRect = address.getBoundingClientRect();
          const firstRect = firstContent.getBoundingClientRect();
          const titleAddressGap = addressRect.top - titleRect.bottom;
          const openerContentGap = firstRect.top - addressRect.bottom;
          if (!near(titleAddressGap, cfg.zone1_opener.title_address_gap_px, .5))
            fail('FP-ZONE1-OPENER-SPACING-028', `Zone1 title-to-address gap must be ${{cfg.zone1_opener.title_address_gap_px}}px; got ${{titleAddressGap.toFixed(2)}}px`);
          const openerStyle=title.closest('[data-style-variant]')?.getAttribute('data-style-variant');
          const expectedOpenerGap=cfg.zone1_opener.opener_content_gap_by_style?.[openerStyle] ?? cfg.zone1_opener.opener_content_gap_px;
          if (!near(openerContentGap, expectedOpenerGap, .5))
            fail('FP-ZONE1-OPENER-SPACING-028', `Zone1 address-to-first-content gap must be ${{expectedOpenerGap}}px; got ${{openerContentGap.toFixed(2)}}px`);
          checks.push('zone1 opener internal spacing checked');
        }}
      }}
      checks.push('zone1 opener canonical class, mode, geometry and computed typography checked');
    }}
  }}
  const ps = cfg.portrait_stack;
  if (ps.atom_selector) {{
    const bad = message => fail('FP-PUBLIC-PORTRAIT-STACK-034', 'portrait stack geometry: ' + message);
    const size = (el,w,h) => el && near(el.getBoundingClientRect().width,w,.5) && near(el.getBoundingClientRect().height,h,.5);
    for (const atom of document.querySelectorAll(ps.atom_selector)) {{
      const portrait=atom.querySelector(':scope > .pa-portrait-stack__portrait'), right=atom.querySelector(':scope > .pa-portrait-stack__right');
      const landscape=right ? [...right.children] : [];
      if (atom.children.length!==2 || !size(atom,ps.width,ps.height) || !size(portrait,ps.portrait_width,ps.height) || landscape.length!==2 || landscape.some(el=>!size(el,ps.landscape_width,ps.landscape_height))) bad('atom dimensions or structure differ');
      if (portrait && right && !near(right.getBoundingClientRect().left-portrait.getBoundingClientRect().right,ps.gap,.5)) bad('column gap differs');
      if (landscape.length===2 && !near(landscape[1].getBoundingClientRect().top-landscape[0].getBoundingClientRect().bottom,ps.gap,.5)) bad('stack gap differs');
      if (portrait?.dataset.photoRole!=='portrait' || landscape.some(el=>el.dataset.photoRole!=='landscape') || atom.querySelectorAll('img').length!==3) bad('photo roles or count differ');
      for(const label of atom.querySelectorAll('.pa-portrait-stack__label,.pa-portrait-stack__label-line')) if(label.scrollWidth>label.clientWidth+1) bad('label overflow');
    }}
    for (const root of document.querySelectorAll(ps.composition_selector)) {{
      const top=root.querySelector(':scope > .pa-top-portrait-stack__top'), atom=root.querySelector(':scope > '+ps.atom_selector);
      if(root.children.length!==2 || !size(root,ps.width,ps.top_height+ps.gap+ps.height) || !size(top,ps.width,ps.top_height) || !atom || top?.dataset.photoRole!=='landscape' || top.querySelectorAll('img').length!==1) bad('composition dimensions or structure differ');
      if(top && atom && !near(atom.getBoundingClientRect().top-top.getBoundingClientRect().bottom,ps.gap,.5)) bad('composition gap differs');
    }}
    checks.push('FP-PUBLIC-PORTRAIT-STACK-034 checked');
  }}
  for (const rule of cfg.gate_rules) {{
    const assertion = rule.assert || {{}};
    let nodes = [...document.querySelectorAll(assertion.selector || '')];
    const required = assertion.required !== false;
    const gateFail = message => fail(rule.id, `${{rule.skill}}: ${{message}}`);
    if (rule.id === 'ZONE1-ORIENTAL-BODY-TYPOGRAPHY-018') {{
      if (cfg.preflight.poster_style?.id !== 'oriental') continue;
      for (const error of cfg.zone1_body_errors || []) gateFail(error);
      nodes = [...new Set((cfg.zone1_body_selectors || []).flatMap(selector => [...document.querySelectorAll(selector)]))];
    }}
    if (rule.id === 'ZONE1-ORIENTAL-SIDE-COPY-017') {{
      for (const error of cfg.zone1_side_copy_plan_errors || []) gateFail(error);
      for (const section of cfg.zone1_sections.filter(s => /\/zone1-oriental-s1-(double-landscape|landscape-triple-portrait)\.html$/.test(String(cfg.module_assets[s.module_id] || '')))) {{
        const roots = [...document.querySelectorAll('[data-zone1-recipe="oriental-s1-double-landscape"], [data-zone1-recipe="oriental-s1-landscape-triple-portrait"]')].filter(n => n.dataset.zone1SectionId === section.section_id);
        if (roots.length !== 1 || roots[0].querySelectorAll('.side__title').length !== 2)
          gateFail(`Zone1 ${{section.section_id}} requires one selected root with two side labels`);
      }}
      const labels = cfg.integrity_contract.module_copy_contract?.zone1?.semantic_side_labels || [];
      for (const node of nodes) {{
        const section = node.closest('[data-zone1-section-id]')?.dataset.zone1SectionId;
        const side = node.closest('.side')?.classList.contains('side--left') ? 'left' : 'right';
        const expected = labels.find(label => label.section_id === section && label.side === side);
        if (cfg.zone1_sections.length && (!expected || normalizeCopy(node.textContent) !== normalizeCopy(expected.text)))
          gateFail(`Zone1 ${{section}} ${{side}} side label differs from its source-bound selection`);
      }}
    }}
    const scope = assertion.package_scope;
    if (scope) {{
      // Activate from the frozen family, never from the presence of a child
      // that a broken output could simply omit. Check each group separately.
      const selected = (cfg.package_modules || []).filter(module =>
        module.package_family?.layout === scope.layout &&
        (!scope.variant || module.package_family?.variant === scope.variant));
      if (!selected.length) {{
        checks.push(`${{rule.skill}}/${{rule.id}} not-applicable: no selected package family in scope`);
        continue;
      }}
      nodes = [];
      for (const group of new Set(selected.map(module => String(module.package_group)))) {{
        const roots = [...document.querySelectorAll('[data-package-group]')].filter(root =>
          root.getAttribute('data-package-group') === group);
        if (roots.length !== 1) {{
          gateFail(`selected package group ${{group}} requires exactly one root, got ${{roots.length}}`);
          continue;
        }}
        const root = roots[0];
        if (root.getAttribute('data-layout') !== scope.layout ||
            (scope.variant === 'oriental' && root.getAttribute('data-package-style') !== 'oriental'))
          gateFail(`package group ${{group}} does not match its frozen family scope`);
        const family = selected.find(module => String(module.package_group) === group)?.package_family;
        const selector = family?.variant === 'oriental' && assertion.oriental_selector ? assertion.oriental_selector : assertion.selector;
        if (family?.variant === 'oriental' && root.getAttribute('data-package-style') !== 'oriental')
          gateFail(`package group ${{group}} is missing its frozen Oriental identity`);
        const matches = [...root.querySelectorAll(selector)].filter(node =>
          node.closest('[data-package-group]') === root);
        if (!matches.length && required)
          gateFail(`package group ${{group}} required selector ${{selector}} is missing`);
        nodes.push(...matches);
      }}
    }}
    if (assertion.type === 'zone1-opener-spacing') {{
      checks.push('zone1 opener spacing assertion covered by canonical opener geometry gate');
    }} else if (assertion.type === 'dom-count') {{
      const minimum = assertion.min ?? 1;
      const maximum = assertion.max ?? minimum;
      if (nodes.length < minimum || nodes.length > maximum)
        gateFail(`selector ${{assertion.selector}} count ${{nodes.length}} is outside ${{minimum}}-${{maximum}}`);
    }} else if (assertion.type === 'zone1-composition-recipe') {{
      const compositions = (cfg.preflight.zone1 && cfg.preflight.zone1.composition) || [];
      const token = String(assertion.plan_token || '');
      const active = compositions.some(value => {{
        const text = String(value);
        return text === token || text.endsWith(`:${{token}}`);
      }});
      if (active) {{
        if (nodes.length !== 1) {{
          gateFail(`selected Zone1 recipe ${{token}} requires exactly one recipe root, found ${{nodes.length}}`);
        }} else {{
          const root = nodes[0];
          const top = root.querySelector(assertion.top_selector);
          const group = root.querySelector(assertion.group_selector);
          const section = group && group.closest('.z1-sec');
          if (!top || !group || !section || root.children[0] !== top || root.children[1] !== section) {{
            gateFail(`Zone1 recipe ${{token}} must order top landscape before the Style 5 section`);
          }} else {{
            const imageNodes = [
              top.querySelector('img'),
              group.querySelector(':scope > .left img'),
              group.querySelector(':scope > .right > .photo img'),
            ];
            const actualOrientations = imageNodes.map(node => node && node.dataset.photoOrientation);
            const expectedOrientations = assertion.orientation_sequence || [];
            if (imageNodes.some(node => !node) || actualOrientations.length !== expectedOrientations.length || actualOrientations.some((value, index) => value !== expectedOrientations[index]))
              gateFail(`Zone1 recipe ${{token}} orientation order must be ${{expectedOrientations.join(' / ')}}`);
            const topRect = top.getBoundingClientRect();
            const sectionRect = section.getBoundingClientRect();
            if (!near(sectionRect.top - topRect.bottom, Number(assertion.gap_px), .25))
              gateFail(`Zone1 recipe ${{token}} top-to-Style5 gap must be ${{assertion.gap_px}}px`);
            if (!near(topRect.width, 710, .25) || !near(topRect.height, 380, .25))
              gateFail(`Zone1 recipe ${{token}} top landscape must render at 710x380`);
          }}
        }}
      }}
    }} else if (assertion.type === 'zone1-oriental-s1') {{
      const orientalActive = Boolean(document.querySelector('[data-zone1-style-variant="oriental"]'));
      if (orientalActive || nodes.length > 0) {{
        if (!nodes.length) gateFail("Oriental Zone1 S1 requires a registered canonical root");
        for (const root of nodes) {{
          const one = selector => root.querySelector(selector);
          const all = selector => [...root.querySelectorAll(selector)];
          const visual = one(assertion.visual_selector || '.visual');
          const stack = one(assertion.photo_stack_selector || '.photo-stack');
          const topPhoto = one(assertion.top_photo_selector || '.photo--top');
          const bottomPhoto = one(assertion.bottom_photo_selector || '.photo--bottom');
          const copy = one(assertion.copy_selector || '.section-copy');
          const copyTitle = one(assertion.copy_title_selector || '.section-copy__title');
          const copyBody = one(assertion.copy_body_selector || '.section-copy__body');
          const sides = all(assertion.side_selector || '.side');
          const sideTitles = all(assertion.side_title_selector || '.side__title');
          const sideRules = all(assertion.side_rule_selector || '.side__rule');
          const sideDots = all(assertion.side_dot_selector || '.side__dot');
          const requiredNodes = [visual, stack, topPhoto, bottomPhoto, copy, copyBody];
          if (requiredNodes.some(node => !node) || sides.length !== 2 || sideTitles.length !== 2 || sideRules.length !== 2 || sideDots.length !== 2) {{
            gateFail('Oriental Zone1 S1 is missing visual, two side-label groups, or copy elements from the canonical asset');
            continue;
          }}
          const rootRect = root.getBoundingClientRect();
          const visualRect = visual.getBoundingClientRect();
          const stackRect = stack.getBoundingClientRect();
          const topRect = topPhoto.getBoundingClientRect();
          const bottomRect = bottomPhoto.getBoundingClientRect();
          const copyRect = copy.getBoundingClientRect();
          const titleRect = copyTitle ? copyTitle.getBoundingClientRect() : null;
          const bodyRect = copyBody.getBoundingClientRect();
          if (!near(rootRect.width, 704, .25) || !near(visualRect.width, 704, .25) || !near(visualRect.height, 584, .25))
            gateFail('Oriental Zone1 S1 root/visual geometry must be 704px wide with a 704x584 visual');
          if (!near(stackRect.left - visualRect.left, 82, .25) || !near(stackRect.width, 540, .25) || !near(stackRect.height, 584, .25))
            gateFail('Oriental Zone1 S1 photo stack must be 540x584 and inset 82px from the visual left edge');
          if (![topRect, bottomRect].every(rect => near(rect.width, 540, .25) && near(rect.height, 287, .25)) || !near(bottomRect.top - topRect.bottom, 10, .25))
            gateFail('Oriental Zone1 S1 requires two 540x287 rectangles separated by exactly 10px');
          const hasCopyTitle = Boolean(copyTitle && (copyTitle.textContent || '').trim()) && getComputedStyle(copyTitle).display !== 'none';
          if (!near(copyRect.top - visualRect.bottom, 26, .25) || (hasCopyTitle && !near(bodyRect.top - titleRect.bottom, 16, .25)))
            gateFail('Oriental Zone1 S1 vertical spacing must be visual→copy 26px and title→body 16px only when a sourced title exists');
          const photos = [...root.querySelectorAll(assertion.photo_selector || '[data-oriental-s1-photo]')];
          const mixed = root.dataset.zone1Recipe === "oriental-s1-landscape-triple-portrait";
          const expectedCount = mixed ? 4 : Number(assertion.count || 2);
          const expectedOrientation = String(assertion.orientation || 'landscape');
          if (photos.length !== expectedCount)
            gateFail(`Oriental Zone1 S1 requires exactly ${{expectedCount}} photo slots, found ${{photos.length}}`);
          else if (photos.some((photo, index) => photo.dataset.photoOrientation !== (mixed && index > 0 ? "portrait" : expectedOrientation)))
            gateFail(`Oriental Zone1 S1 photo slots must all be ${{expectedOrientation}}`);
          if (mixed) {{
            const row = bottomPhoto, cells = [...row.querySelectorAll(':scope > .portrait-cell')];
            if (cells.length !== 3 || getComputedStyle(row).display !== 'grid' || !near(getComputedStyle(row).columnGap,10,.25)) gateFail('Oriental mixed S1 requires three portrait cells with a 10px grid gap');
            cells.forEach((cell,index) => {{
              const r=cell.getBoundingClientRect();
              if(!near(r.width,520/3,.25)||!near(r.height,287,.25)||!near(r.top,bottomRect.top,.25)||!near(r.left,bottomRect.left+index*(520/3+10),.25)) gateFail('Oriental mixed S1 portrait geometry differs');
            }});
          }}
          const words = [...root.querySelectorAll(assertion.style_word_selector || '[data-style-word]')];
          if (words.length !== 1)
            gateFail(`Oriental Zone1 S1 requires exactly one centered style word, found ${{words.length}}`);
          else {{
            const word = words[0];
            const wordStyle = getComputedStyle(word);
            const wordRect = word.getBoundingClientRect();
            const seamCenter = (topRect.bottom + bottomRect.top) / 2;
            if (!near(wordStyle.maxWidth, Number(assertion.style_word_safe_width_px || 480), .25) ||
                !near((wordRect.left + wordRect.right) / 2, (stackRect.left + stackRect.right) / 2, .25) ||
                !near((wordRect.top + wordRect.bottom) / 2, seamCenter, .5) ||
                !near(wordStyle.opacity, .4, .01) || wordStyle.color !== 'rgb(242, 209, 139)' ||
                !near(wordStyle.lineHeight, parseFloat(wordStyle.fontSize), .5) ||
                parseFloat(wordStyle.fontSize) < 48 || parseFloat(wordStyle.fontSize) > 86 ||
                !/^[A-Za-z]+$/.test(word.textContent.trim()))
              gateFail('Oriental Zone1 S1 style word must be one English word, centered on the image seam, 48-86px, 40% #F2D18B, with a 480px safe width');
          }}
          if (hasCopyTitle) {{
            const titleStyle = getComputedStyle(copyTitle);
            const titleBefore = getComputedStyle(copyTitle, '::before').content;
            const titleAfter = getComputedStyle(copyTitle, '::after').content;
            if (!near(titleStyle.fontSize, 32, .25) || titleStyle.fontWeight !== '500' || titleStyle.whiteSpace !== 'nowrap' || /[\[\]【】]/.test(copyTitle.textContent) || titleBefore.includes('[') || titleAfter.includes(']'))
              gateFail('Oriental Zone1 narrative title must be 32px/500 nowrap and must not carry brackets');
          }}
          const bodyStyle = getComputedStyle(copyBody);
          if (!near(copyRect.width, 540, .25) || !near(bodyRect.width, 540, .25) || !near(bodyStyle.fontSize, 24, .25) || !near(bodyStyle.lineHeight, 38.4, .5) || bodyStyle.fontWeight !== '400' || !/Sky Heart|Sky_Heart/i.test(bodyStyle.fontFamily))
            gateFail('Oriental Zone1 narrative body must be 540px wide and use Sky Heart Regular 24px/1.6');
          const visualCenter = (visualRect.left + visualRect.right) / 2;
          for (const side of sides) {{
            const rect = side.getBoundingClientRect();
            if (!near(rect.top - visualRect.top, 103, .25) || !near(rect.width, 56, .25) || !near(rect.height, 442, .25))
              gateFail('Oriental Zone1 side labels must retain canonical 56x442 geometry at y=103');
          }}
          if (!(sides[0].getBoundingClientRect().right < visualCenter && sides[1].getBoundingClientRect().left > visualCenter))
            gateFail('Oriental Zone1 must retain one side-label group on each side of the photo stack');
          for (const sideTitle of sideTitles) {{
            const style = getComputedStyle(sideTitle);
            if (!near(style.fontSize, 56, .25) || style.fontWeight !== '400' || !/Sky Heart|Sky_Heart/i.test(style.fontFamily))
              gateFail('Oriental Zone1 side labels must use Sky Heart Regular 56px');
          }}
          for (const ruleNode of sideRules) {{
            const rect = ruleNode.getBoundingClientRect();
            const style = getComputedStyle(ruleNode);
            if (!near(rect.width, 1, .25) || !near(rect.height, 266, .25) || !near(style.opacity, .72, .01))
              gateFail('Oriental Zone1 side rules must be 1x266px at 72% opacity');
          }}
          for (const dot of sideDots) {{
            const rect = dot.getBoundingClientRect();
            if (!near(rect.width, 8, .25) || !near(rect.height, 8, .25) || parseFloat(getComputedStyle(dot).borderRadius) < 4)
              gateFail('Oriental Zone1 side dots must remain 8px circles');
          }}
        }}
      }}
    }} else if (assertion.type === 'zone1-adjacent-layout-rhythm') {{
      const layoutSelector = String(assertion.layout_selector || '[data-zone1-layout]');
      if (nodes.length === 0 && required) {{
        gateFail('Zone1 layout rhythm requires at least one section wrapper');
      }} else {{
        for (const section of nodes) {{
          const layouts = [...section.querySelectorAll(layoutSelector)]
            .filter(node => {{
              const rect = node.getBoundingClientRect();
              const style = getComputedStyle(node);
              return style.display !== 'none' && style.visibility !== 'hidden' && Number(style.opacity) > 0 && rect.width > 0 && rect.height > 0;
            }})
            .filter(node => node.closest(assertion.selector) === section)
            .map(node => ({{node, token: (node.getAttribute('data-zone1-layout') || '').trim()}}));
          for (let index = 0; index < layouts.length; index += 1) {{
            if (!layouts[index].token) {{
              gateFail('every visible Zone1 layout atom must declare a non-empty data-zone1-layout token');
              break;
            }}
            if (index > 0 && layouts[index - 1].token === layouts[index].token) {{
              const sectionId = section.getAttribute('data-zone1-section-id') || 'unknown';
              gateFail(`Zone1 section ${{sectionId}} repeats adjacent layout ${{layouts[index].token}}`);
              break;
            }}
          }}
        }}
      }}
    }} else if (assertion.type === 'zone1-module-section-binding') {{
      if (cfg.zone1_module_binding_required) {{
        const expected = (cfg.zone1_sections || []).map(item => String(item.section_id || '').trim());
        const actual = nodes.map(node => String(node.getAttribute('data-zone1-section-id') || '').trim());
        if (expected.some(id => !id)) gateFail('Every planned Zone1 module must declare section_id');
        if (new Set(expected).size !== expected.length) gateFail('Planned Zone1 section_id values must be unique');
        if (new Set(actual).size !== actual.length) gateFail('Rendered data-zone1-section-id values must be unique');
        for (const node of nodes) {{
          if (node.parentElement && node.parentElement.closest('[data-zone1-section-id]'))
            gateFail(`Zone1 section ${{node.getAttribute('data-zone1-section-id') || 'unknown'}} is nested inside another Zone1 section`);
        }}
        if (expected.length !== actual.length || expected.some((id, index) => actual[index] !== id))
          gateFail(`Zone1 module/section binding mismatch: expected [${{expected.join(', ')}}], got [${{actual.join(', ')}}]`);
      }}
    }} else if (assertion.type === 'zone1-section-spacing') {{
      const gap = Number(assertion.gap_px ?? 64);
      const tolerance = Number(assertion.tolerance_px ?? .5);
      const ordered = nodes
        .map(node => ({{node, rect: node.getBoundingClientRect()}}))
        .filter(item => item.rect.width > 0 && item.rect.height > 0)
        .sort((a, b) => a.rect.top - b.rect.top);
      if (ordered.length === 0 && required) {{
        gateFail('Zone1 section spacing requires at least one visible section wrapper, found 0');
      }} else {{
        for (let index = 0; index < ordered.length - 1; index += 1) {{
          const current = ordered[index];
          const next = ordered[index + 1];
          const actual = next.rect.top - current.rect.bottom;
          if (!near(actual, gap, tolerance)) {{
            const currentId = current.node.getAttribute('data-zone1-section-id') || index;
            const nextId = next.node.getAttribute('data-zone1-section-id') || index + 1;
            gateFail(`Zone1 section gap ${{currentId}} -> ${{nextId}} must be ${{gap}}px, got ${{actual.toFixed(2)}}px`);
            break;
          }}
        }}
      }}
    }} else if (assertion.type === 'zone1-structure-closed') {{
      const roots = modernPoster ? [...document.querySelectorAll(".modern-scene--zone1")] : nodes;
      const planKey = String(assertion.plan_key || 'text_carrier_selectors');
      const zonePlan = cfg.preflight.zone1 || {{}};
      const carriers = zonePlan[planKey];
      if (cfg.zone1_text_carrier_errors.length) {{
        cfg.zone1_text_carrier_errors.forEach(gateFail);
      }} else if (!Array.isArray(carriers)) {{
        gateFail(`preflight.zone1.${{planKey}} must declare selected-asset text carriers`);
      }} else if (roots.length !== 1) {{
        gateFail(`Zone1 closed structure requires exactly one ${{assertion.selector}} root, found ${{roots.length}}`);
      }} else {{
        const root = roots[0];
        const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
        let textNode = walker.nextNode();
        while (textNode) {{
          const value = (textNode.nodeValue || '').trim();
          if (value && !textNode.parentElement.closest('script,style,template')) {{
            const owner = textNode.parentElement;
            const carrier = owner && carriers.map(selector => owner.closest(selector)).find(node => node && root.contains(node));
            const computed = owner && getComputedStyle(owner);
            const visible = Boolean(owner && computed && computed.display !== 'none' && computed.visibility !== 'hidden' && Number(computed.opacity) > 0 && owner.getClientRects().length);
            if (!carrier) {{
              gateFail(`unplanned visible-text structure in Zone1: ${{owner ? owner.tagName.toLowerCase() + (owner.className ? '.' + String(owner.className).trim().replace(/\\s+/g, '.') : '') : 'unknown'}}`);
              break;
            }}
            if (!visible) {{
              gateFail(`hidden contract-only Zone1 copy is forbidden: ${{value.slice(0, 24)}}`);
              break;
            }}
          }}
          textNode = walker.nextNode();
        }}
      }}
    }} else if (assertion.type === 'zone2-content-layout') {{
      if (nodes.length !== 1) {{
        gateFail(`Zone2 closed layout requires exactly one root, found ${{nodes.length}}`);
      }} else {{
        const root = nodes[0];
        const groupedItems = [...root.querySelectorAll(':scope > [data-zone2-item-id]')];
        const contractItems = cfg.content_contract && cfg.content_contract.zone2 && cfg.content_contract.zone2.items;
        const groupedBodyMode = groupedItems.length && Array.isArray(contractItems) &&
          contractItems.length === groupedItems.length && contractItems.every(item => String(item && item.body || '').trim());
        if (groupedBodyMode) {{
          if (!Array.isArray(contractItems) || groupedItems.length !== contractItems.length)
            gateFail('Zone2 grouped layout count must equal content-contract.json zone2.items');
          for (let index = 0; index < groupedItems.length; index += 1) {{
            const group = groupedItems[index];
            const expected = contractItems && contractItems[index];
            const grid = group.querySelector(':scope > .facility-grid, :scope > .facility > [data-zone2-layout], :scope > .gongqu [data-zone2-layout], :scope > [data-zone2-layout]');
            const copy = group.querySelector(':scope > .zone2-copy, :scope > .gongqu .grp .right .body, :scope > [data-zone2-layout] .pa-style5__body[data-zone2-body]');
            if (!expected || group.getAttribute('data-zone2-item-id') !== String(expected.id || '')) {{
              gateFail(`Zone2 grouped item ${{index + 1}} id differs from the content contract`);
              break;
            }}
            const sharedRecipe = Boolean(grid && copy && (grid.closest('.gongqu') || grid.contains(copy)));
            if (!grid || !grid.hasAttribute('data-zone2-layout') || !copy || (!sharedRecipe && !group.querySelector(':scope > .facility')?.nextElementSibling?.isSameNode(copy))) {{
              gateFail(`Zone2 grouped item ${{index + 1}} requires one marked layout and its registered body copy`);
              break;
            }}
            const style = getComputedStyle(copy);
            if ((!sharedRecipe && (!near(style.width, 540) || !near(style.marginTop, 28) || style.textAlign !== 'center')) ||
                !near(style.fontSize, 24) || !near(style.lineHeight, 38.4) || style.fontWeight !== '400') {{
              gateFail(`Zone2 grouped item ${{index + 1}} body typography differs from the F1 contract`);
              break;
            }}
            if (copy.textContent.trim() !== String(expected.body || '').trim()) {{
              gateFail(`Zone2 grouped item ${{index + 1}} body differs from content-contract.json`);
              break;
            }}
            if (grid.querySelector('.label, .facility-overlay-label')) {{
              gateFail(`Zone2 grouped item ${{index + 1}} forbids image-overlay labels`);
              break;
            }}
          }}
        }} else {{
        const directChildren = [...root.children];
        const carriers = directChildren.filter(node =>
          node.hasAttribute('data-zone2-layout') ||
          (node.matches('.facility') && [...node.children].filter(child => child.hasAttribute('data-zone2-layout')).length === 1));
        const layouts = carriers.map(node => node.hasAttribute('data-zone2-layout')
          ? node
          : [...node.children].find(child => child.hasAttribute('data-zone2-layout'))).filter(Boolean);
        const copy = root.querySelector(':scope > .zone2-copy');
        const embeddedCopies = layouts.flatMap(layout =>
          [...layout.querySelectorAll('.grp .right .body, .pa-style5__body[data-zone2-body]')].filter(node => !node.closest('.zone2-copy')));
        const expectedBody = String(cfg.content_contract && cfg.content_contract.zone2 && cfg.content_contract.zone2.body || '').trim();
        const allowed = directChildren.every(node =>
          node.matches('[data-module-title="zone2"], [data-zone2-layout], .facility, .zone2-copy'));
        if (!allowed) gateFail('Zone2 contains an unplanned direct child');
        if (!layouts.length) gateFail('Zone2 requires at least one marked image layout');
        const facilities = [...root.querySelectorAll('.facility')];
        if (facilities.length) {{
          for (const facility of facilities) {{
            if (facility.hasAttribute('data-zone2-layout')) continue;
            const marked = [...facility.children].filter(node => node.hasAttribute('data-zone2-layout'));
            if (marked.length !== 1) {{
              gateFail('each Zone2 facility requires exactly one direct data-zone2-layout root');
              break;
            }}
          }}
        }}
        if (expectedBody) {{
          const externalMode = Boolean(copy);
          const embeddedMode = embeddedCopies.length === 1;
          if (externalMode === embeddedMode) {{
            gateFail('sourced Zone2 body requires exactly one external or registered embedded copy carrier');
          }} else if (externalMode) {{
            const lastCarrier = carriers[carriers.length - 1];
            if (!lastCarrier || lastCarrier.nextElementSibling !== copy)
              gateFail('Zone2 external body must immediately follow the complete image-layout carrier group');
            const style = getComputedStyle(copy);
            if (!near(style.width, 540) || !near(style.marginTop, 28) ||
                !near(style.fontSize, 24) || !near(style.lineHeight, 38.4) ||
                style.fontWeight !== '400' || style.textAlign !== 'center')
              gateFail('Zone2 body typography must be 540px, 28px top gap, PingFang 24/1.6 regular and centered');
            if (copy.textContent.trim() !== expectedBody)
              gateFail('Zone2 body must exactly equal content-contract.json zone2.body');
          }} else if (embeddedCopies[0].textContent.trim() !== expectedBody) {{
            gateFail('Zone2 embedded body must exactly equal content-contract.json zone2.body');
          }}
        }} else {{
          if (copy || embeddedCopies.length) gateFail('Zone2 rendered body copy without sourced content-contract.json zone2.body');
        }}
        }}
      }}
    }} else if (assertion.type === 'zone2-section-copy-ownership') {{
      if (nodes.length !== 1) {{
        gateFail(`Zone2 copy ownership requires exactly one root, found ${{nodes.length}}`);
      }} else {{
        const root = nodes[0];
        const zone2 = cfg.content_contract && cfg.content_contract.zone2;
        const sections = zone2 && zone2.sections;
        if (Array.isArray(sections) && sections.length) {{
          const sectionRoots = [...root.querySelectorAll(':scope > [data-zone2-item-id]')];
          if (sectionRoots.length !== sections.length) {{
            gateFail(`Zone2 copy ownership expected ${{sections.length}} section roots, found ${{sectionRoots.length}}`);
          }} else {{
            for (let index = 0; index < sections.length; index += 1) {{
              const expected = sections[index] || {{}};
              const section = sectionRoots[index];
              const expectedBody = String(resolveContractRef(expected.body_ref) || '').trim();
              const carriers = [...section.querySelectorAll('.zone2-copy, .grp .right .body, .pa-style5__body[data-zone2-body]')].filter(node => {{
                const style = getComputedStyle(node);
                const rect = node.getBoundingClientRect();
                return style.display !== 'none' && style.visibility !== 'hidden' && Number(style.opacity) > 0 && rect.width > 0 && rect.height > 0;
              }});
              if (section.getAttribute('data-zone2-item-id') !== String(expected.id || '')) {{
                gateFail(`Zone2 section ${{index + 1}} copy owner id differs from content-contract.json`);
                break;
              }}
              if (expectedBody) {{
                if (carriers.length !== 1) {{
                  gateFail(`Zone2 section ${{index + 1}} requires exactly one visible layout-approved body carrier, found ${{carriers.length}}`);
                  break;
                }}
                if (carriers[0].textContent.trim() !== expectedBody) {{
                  gateFail(`Zone2 section ${{index + 1}} rendered another section's body or changed its sourced text`);
                  break;
                }}
              }} else if (carriers.length) {{
                gateFail(`Zone2 section ${{index + 1}} rendered body copy without an owned body_ref`);
                break;
              }}
            }}
          }}
        }}
      }}
    }} else if (assertion.type === 'zone2-item-semantics') {{
      if (nodes.length !== 1) {{
        gateFail(`Zone2 item semantics require exactly one root, found ${{nodes.length}}`);
      }} else {{
        const root = nodes[0];
        const cells = [...root.querySelectorAll('[data-zone2-layout] img')]
          .map(img => img.closest('.cell') || img.parentElement)
          .filter(Boolean);
        const zone2 = cfg.content_contract && cfg.content_contract.zone2;
        const items = zone2 && zone2.items;
        if (!Array.isArray(items) || !items.length) {{
          gateFail('content-contract.json zone2.items must be a non-empty semantic item list');
        }} else {{
          const photoCount = item => Number(item && item.photo_count);
          const sections = zone2 && zone2.sections;
          if (Array.isArray(sections) && sections.length) {{
            const sectionRoots = [...root.querySelectorAll(':scope > [data-zone2-item-id]')];
            if (sectionRoots.length !== sections.length)
              gateFail(`Zone2 HTML section count ${{sectionRoots.length}} does not match PDF contract count ${{sections.length}}`);
            for (let index = 0; index < Math.min(sectionRoots.length, sections.length); index += 1) {{
              const section = sectionRoots[index];
              const contractSection = sections[index] || {{}};
              if (section.getAttribute('data-zone2-item-id') !== String(contractSection.id || '') ||
                  section.getAttribute('data-zone2-source-group') !== String(contractSection.source_group || ''))
                gateFail(`Zone2 section ${{index + 1}} must bind PDF ${{contractSection.id || ''}} to image group ${{contractSection.source_group || ''}}`);
              const sectionImages = section.querySelectorAll('[data-zone2-layout] img').length;
              if (sectionImages !== Number(contractSection.photo_count))
                gateFail(`Zone2 section ${{index + 1}} image count ${{sectionImages}} differs from contract ${{contractSection.photo_count}}`);
            }}
          }}
          const total = items.reduce((sum, item) => sum + photoCount(item), 0);
          const modes = new Set(items.map(item => Boolean(item && item.render_label)));
          if (items.some(item => !Number.isInteger(photoCount(item)) || photoCount(item) < 1))
            gateFail('every Zone2 item requires a positive integer photo_count');
          if (total !== cells.length)
            gateFail(`Zone2 photo_count total ${{total}} does not match rendered cell count ${{cells.length}}`);
          if (modes.size !== 1)
            gateFail('one F1 grid cannot mix labeled facility_item and unlabeled section_group semantics');
          const labeled = modes.size === 1 && modes.has(true);
          if (labeled) {{
            if (items.some(item => item.semantic_role !== 'facility_item' || photoCount(item) !== 1 || !String(item.name || '').trim())) {{
              gateFail('labeled F1 requires one named facility_item per photo');
            }} else if (cells.length === items.length) {{
              for (let index = 0; index < cells.length; index += 1) {{
                const labels = [...cells[index].querySelectorAll('.label, .facility-overlay-label')];
                const visible = labels.filter(label => {{
                  const style = getComputedStyle(label);
                  const rect = label.getBoundingClientRect();
                  return !label.hidden && style.display !== 'none' && style.visibility !== 'hidden' &&
                    Number(style.opacity) > 0 && rect.width > 0 && rect.height > 0;
                }});
                if (labels.length !== 1 || visible.length !== 1 || visible[0].textContent.trim() !== String(items[index].name).trim()) {{
                  gateFail(`Zone2 facility_item ${{index + 1}} requires exactly one visible, exact-name overlay label`);
                  break;
                }}
              }}
            }}
          }} else {{
            if (items.some(item => item.semantic_role !== 'section_group'))
              gateFail('unlabeled F1 items must use semantic_role section_group');
            if (root.querySelector('[data-zone2-layout] .label, [data-zone2-layout] .facility-overlay-label'))
              gateFail('section_group F1 forbids per-image label nodes, including hidden compatibility shims');
          }}
        }}
      }}
    }} else if (assertion.type === 'zone2-odd-feature') {{
      const sourceZone2 = cfg.content_contract && cfg.content_contract.zone2;
      if (sourceZone2?.featured_item && nodes.length !== 1)
        gateFail('odd-feature source selection requires exactly one registered grid');
      for (const node of nodes)
        for (const error of validateZone2OddFeature(node, sourceZone2)) gateFail(error);
    }} else if (assertion.type === 'oriental-notice-reference') {{
      if (document.querySelector('.poster[data-style-variant="oriental"]')) {{
        if (nodes.length !== 1) gateFail(`oriental notice requires exactly one canonical reference root, found ${{nodes.length}}`);
        else {{
          const label = nodes[0].querySelector('.notice-list .tag');
          const body = nodes[0].querySelector('.notice-list .content');
          const pingfang = node => node && getComputedStyle(node).fontFamily.toLowerCase().includes('pingfang sc');
          if (!label || getComputedStyle(label).color !== 'rgb(136, 113, 106)' || !pingfang(label))
            gateFail('oriental notice labels must compute to #88716A in PingFang SC');
          if (!body || getComputedStyle(body).color !== 'rgb(93, 69, 62)' || !pingfang(body))
            gateFail('oriental notice body must compute to #5D453E in PingFang SC');
        }}
      }}
    }} else if (assertion.type === 'oriental-panel-stroke') {{
      validatePackageStrokes(cfg, gateFail, checks, rule);
    }} else if (assertion.type === 'package-oriental-style') {{
      const stylePlan = (cfg.preflight && cfg.preflight.package_style) || {{}};
      if (stylePlan.id === 'oriental') {{
        const families = (cfg.package_modules || []).filter(module => module.package_family?.variant === 'oriental');
        const groups = new Map(families.map(module => [String(module.package_group), module]));
        if (!groups.size) gateFail('Oriental package style requires frozen package groups');
        for (const [group, module] of groups) {{
          const matches = nodes.filter(node => node.getAttribute('data-package-group') === group);
          if (matches.length !== 1) gateFail(`Oriental package group ${{group}} requires exactly one root, found ${{matches.length}}`);
          if (matches.some(node => node.getAttribute('data-layout') !== module.package_family.layout))
            gateFail(`Oriental package group ${{group}} layout differs from frozen family`);
        }}
        for (const node of nodes) {{
          if (!groups.has(node.getAttribute('data-package-group')) || node.parentElement?.closest('[data-package-group]'))
            gateFail('unplanned or nested Oriental package root');
        }}
        const roots = nodes.filter(node => groups.has(node.getAttribute('data-package-group')) && !node.parentElement?.closest('[data-package-group]'));
        const expectedCounts = stylePlan.minimum_role_counts || {{}};
        const roles = ['header', 'price-room-copy', 'benefit-tag', 'benefit-body', 'rule-key', 'rule-body'];
        // Frozen counts are poster-wide totals, not a quota for every group.
        for (const role of roles) {{
          const actual = roots.reduce((sum, root) => sum + [...root.querySelectorAll(`[data-oriental-role="${{role}}"]`)].filter(node => node.closest('[data-package-group]') === root).length, 0);
          const expected = Number(expectedCounts[role]);
          if (!Number.isInteger(expected) || actual < expected)
            gateFail(`oriental role ${{role}} requires at least ${{expected}} nodes, found ${{actual}}`);
        }}
        for (const root of roots) {{
          const normalizePath = value => String(value || '').replace(/\s+/g, '');
          const expectedPath = normalizePath(assertion.header_path);
          for (const header of root.querySelectorAll('[data-oriental-role="header"]')) {{
            const paths = [...header.querySelectorAll('svg path')];
            let component = header.querySelector('[data-oriental-header-component="canonical-mask-v1"]');
            // Registered N marks the host; its direct child carries the mask.
            const group = header.closest('[data-package-group]');
            const selected = (cfg.package_modules || []).filter(module =>
              String(module.package_group) === group?.getAttribute('data-package-group'));
            const selectedN = selected.length > 0 && selected.every(module =>
              module.package_family?.layout === 'N' && module.package_family?.variant === 'oriental' &&
              String(module.asset || '').endsWith('/oriental/package-N-oriental.html'));
            if (!component && selectedN && header.matches('[data-oriental-header-component="canonical-mask-v1"]'))
              component = header.querySelector(':scope > .oriental-header-shape');
            const maskImage = component ? (getComputedStyle(component).webkitMaskImage || getComputedStyle(component).maskImage || '') : '';
            const inlineApproved = paths.length === 1 && normalizePath(paths[0].getAttribute('d')) === expectedPath;
            const componentApproved = component && maskImage.includes('data:image/svg+xml');
            if (!inlineApproved && !componentApproved)
              gateFail('every oriental header must use the approved inline path or canonical mask component');
            if (componentApproved) {{
              const headerRect = header.getBoundingClientRect();
              const componentRect = component.getBoundingClientRect();
              const componentStyle = getComputedStyle(component);
              if (componentRect.width <= 0 || componentRect.height <= 0 || componentStyle.visibility === 'hidden' || Number(componentStyle.opacity) === 0)
                gateFail('canonical oriental header component must remain visible');
              if (!near(componentRect.left, headerRect.left, .5) || !near(componentRect.top, headerRect.top, .5) ||
                  !near(componentRect.width, headerRect.width, .5) || !near(componentRect.height, headerRect.height, .5))
                gateFail('canonical oriental header component must stretch exactly to the host header bounds');
              if (componentStyle.clipPath !== 'none' || componentStyle.webkitClipPath !== 'none')
                gateFail('canonical oriental header component must not be reshaped by clip-path');
            }}
          }}
          const fontIncludes = (node, family) => getComputedStyle(node).fontFamily.toLowerCase().includes(family.toLowerCase());
          for (const node of root.querySelectorAll('[data-oriental-role="price-room-copy"]')) {{
            const expectedFamily = node.closest('[data-oriental-role="header"]') ? 'PingFang SC' : 'Sky Heart Clear Serif SC';
            if (!fontIncludes(node, expectedFamily)) gateFail(`oriental role price-room-copy must compute to ${{expectedFamily}}`);
          }}
          for (const role of ['benefit-tag', 'rule-key']) {{
            for (const node of root.querySelectorAll(`[data-oriental-role="${{role}}"]`))
              if (!fontIncludes(node, 'Sky Heart Clear Serif SC')) gateFail(`oriental role ${{role}} must compute to Sky Heart`);
          }}
          for (const role of ['benefit-body', 'rule-body']) {{
            for (const node of root.querySelectorAll(`[data-oriental-role="${{role}}"]`))
              if (!fontIncludes(node, 'PingFang SC')) gateFail(`oriental role ${{role}} must compute to PingFang`);
          }}
          for (const tag of root.querySelectorAll('[data-oriental-role="benefit-tag"]')) {{
            const icon = tag.querySelector('img,svg');
            const group = tag.closest('[data-package-group]');
            const selected = (cfg.package_modules || []).filter(module =>
              String(module.package_group) === group?.getAttribute('data-package-group'));
            const textOnlyN = selected.length > 0 && selected.every(module =>
              module.package_family?.layout === 'N' && module.package_family?.variant === 'oriental' &&
              String(module.asset || '').endsWith('/oriental/package-N-oriental.html'));
            if (textOnlyN) {{
              if (icon) gateFail('selected Oriental N benefit categories must remain text-only');
              continue;
            }}
            // Text may be a direct text node (E/L) or a label span (A/B).
            // previousElementSibling ignores direct text and wrongly rejects E/L.
            const preceding = document.createRange();
            preceding.selectNodeContents(tag);
            if (icon) preceding.setEndBefore(icon);
            if (!icon || !preceding.toString().trim())
              gateFail('every oriental benefit category must be followed by an icon in the same tag group');
          }}
          for (const icon of root.querySelectorAll('[data-benefit-icon="food"]')) {{
            const matrix = new DOMMatrixReadOnly(getComputedStyle(icon).transform);
            const halfSqrt = Math.SQRT1_2;
            if (!near(matrix.a, halfSqrt, .01) || !near(matrix.b, -halfSqrt, .01) || !near(matrix.c, halfSqrt, .01) || !near(matrix.d, halfSqrt, .01))
              gateFail('oriental food benefit icon must rotate counter-clockwise by exactly 45 degrees');
          }}
        }}
      }}
    }} else if (assertion.type === 'package-carrier-width-alignment') {{
      const tolerance = Number(assertion.tolerance_px ?? 1);
      const roleSelector = assertion.role_selector || '[data-package-role]';
      const roleNames = new Set(assertion.roles || ['price-room', 'benefits', 'rules']);
      for (const group of nodes) {{
        const roles = [...group.querySelectorAll(roleSelector)]
          .filter(role => roleNames.has(role.getAttribute('data-package-role')));
        const carriers = [];
        for (const role of roles) {{
          let carrier = role;
          while (carrier.parentElement && carrier.parentElement !== group) carrier = carrier.parentElement;
          if (carrier.parentElement !== group) {{
            gateFail(`Package group ${{group.getAttribute('data-package-group') || 'unknown'}} has a role outside its direct carrier tree`);
            continue;
          }}
          if (!carriers.includes(carrier)) carriers.push(carrier);
        }}
        const visible = carriers
          .map(carrier => ({{carrier, rect: carrier.getBoundingClientRect()}}))
          .filter(item => item.rect.width > 0 && item.rect.height > 0);
        if (visible.length < 2) continue;
        const reference = visible[0].rect;
        for (const item of visible.slice(1)) {{
          if (!near(item.rect.left, reference.left, tolerance) ||
              !near(item.rect.right, reference.right, tolerance) ||
              !near(item.rect.width, reference.width, tolerance)) {{
            gateFail(`Package carriers must share rendered left/right edges and width; expected left=${{reference.left.toFixed(2)}} right=${{reference.right.toFixed(2)}} width=${{reference.width.toFixed(2)}}, got left=${{item.rect.left.toFixed(2)}} right=${{item.rect.right.toFixed(2)}} width=${{item.rect.width.toFixed(2)}}`);
            break;
          }}
        }}
      }}
    }} else if (assertion.type === 'package-b-asset-fill') {{
      const expectedRows = assertion.row_colors_rgb || [];
      const propertyAllowed = (module, selector, property) => (module.allowed_css_overrides || []).some(item =>
        item && item.selector === selector && item.property === property && String(item.reason || '').trim()
      );
      for (const root of nodes) {{
        const group = root.getAttribute('data-package-group');
        const module = (cfg.package_modules || []).find(item => String(item.package_group) === String(group));
        if (!module || !String(module.asset || '').endsWith('/oriental/package-B-oriental.html')) continue;
        const rows = [...root.querySelectorAll('.oriental-table-row--data')];
        for (let index = 0; index < Math.min(3, rows.length, expectedRows.length); index += 1) {{
          const selector = `.oriental-table-row--data:nth-child(${{index + 2}})`;
          const actual = rgb(getComputedStyle(rows[index]).backgroundColor);
          const expected = expectedRows[index];
          const matches = actual && expected && actual.every((value, channel) => value === expected[channel]);
          if (!matches && !propertyAllowed(module, selector, 'background'))
            gateFail(`Package B row ${{index + 1}} block fill must match its selected asset or declare an exact background override`);
        }}
        const benefits = root.querySelector('.oriental-benefits');
        if (benefits) {{
          const selector = '.oriental-benefits';
          const fill = getComputedStyle(benefits).backgroundImage;
          const canonicalStart = String(assertion.benefits_start_rgb || '').replace(/\s+/g, '');
          const canonicalGradient = String(assertion.benefits_gradient || '').replace(/\s+/g, '');
          const matchesFill = canonicalGradient ? fill.replace(/\s+/g, '') === canonicalGradient : fill.replace(/\s+/g, '').includes(canonicalStart);
          if (canonicalStart && !matchesFill && !propertyAllowed(module, selector, 'background'))
            gateFail('Package B benefits block fill must preserve the selected asset gradient or declare an exact background override');
        }}
      }}
    }} else if (assertion.type === 'package-role-overflow') {{
      const tolerance = Number(assertion.tolerance_px || 1);
      const visible = node => {{
        const style = getComputedStyle(node);
        const rect = node.getBoundingClientRect();
        return style.display !== 'none' && style.visibility !== 'hidden' && Number(style.opacity) > 0 && rect.width > 0 && rect.height > 0;
      }};
      for (const root of nodes) {{
        const roles = [...root.querySelectorAll('[data-package-role]')];
        const roleNames = roles.map(role => role.dataset.packageRole);
        const allowedRoles = new Set(['price-room', 'benefits', 'rules']);
        const requiredRoles = new Set(['price-room']);
        if (root.dataset.benefitsState === 'present') requiredRoles.add('benefits');
        if (root.dataset.rulesState === 'present') requiredRoles.add('rules');
        const missingRoles = [...requiredRoles].filter(role => !roleNames.includes(role));
        const unknownRoles = roleNames.filter(role => !allowedRoles.has(role));
        if (missingRoles.length) {{ gateFail(`package family root is missing semantic roles: ${{missingRoles.join(', ')}}`); continue; }}
        if (unknownRoles.length) {{ gateFail(`package family root has unknown semantic roles: ${{unknownRoles.join(', ')}}`); continue; }}
        for (const role of roles) {{
          if (!visible(role)) continue;
          const roleRect = role.getBoundingClientRect();
          if (role.scrollWidth > role.clientWidth + tolerance || role.scrollHeight > role.clientHeight + tolerance) {{
            gateFail(`package role ${{role.dataset.packageRole}} scroll overflow: ${{role.scrollWidth}}×${{role.scrollHeight}} inside ${{role.clientWidth}}×${{role.clientHeight}}`);
            break;
          }}
          const descendants = [...role.querySelectorAll('*')].filter(visible);
          const outside = descendants.find(child => {{
            const rect = child.getBoundingClientRect();
            return rect.left < roleRect.left - tolerance || rect.right > roleRect.right + tolerance ||
              rect.top < roleRect.top - tolerance || rect.bottom > roleRect.bottom + tolerance;
          }});
          if (outside) {{
            gateFail(`package role ${{role.dataset.packageRole}} child escapes carrier: ${{outside.tagName.toLowerCase()}}.${{String(outside.className || '').trim().replace(/\s+/g, '.')}}`);
            break;
          }}
        }}
      }}
    }} else if (assertion.type === 'package-a-state') {{
      const packageA = (cfg.package_modules || []).find(item => String(item.asset || '').endsWith('/package-A-yuemushan.html'));
      if (packageA) {{
        const headCells = [...document.querySelectorAll('.package-section .card__head > div')];
        if (headCells.length !== 2 || headCells[0].textContent.trim() !== '价格' || headCells[1].textContent.trim() !== '房型')
          gateFail('Package A header relationship must remain exactly 价格 | 房型');
        for (const row of document.querySelectorAll('.package-section .card__row')) {{
        const bodyCells = [...row.querySelectorAll(':scope > .card__col')];
        if (headCells.length === 2 && bodyCells.length === 2) {{
          const headRects = headCells.map(node => node.getBoundingClientRect());
          const bodyRects = bodyCells.map(node => node.getBoundingClientRect());
          if (!near(headRects[0].width, bodyRects[0].width, 1) ||
              !near(headRects[1].width, bodyRects[1].width, 1) ||
              !near(headRects[0].right, bodyRects[0].right, 1))
            gateFail('Package A header and body must share the same two-column track widths and divider position');
        }} else {{
          gateFail('Package A requires exactly two header cells and two body columns');
        }}
        }}
        const stateRows = (cfg.preflight && cfg.preflight.package_states) || [];
        const decision = stateRows.find(item => String(item.package_group) === String(packageA.package_group));
        const state = decision && decision.state;
        if (state !== 'breathing' && state !== 'edge') {{
          gateFail('Package A requires a frozen breathing or edge state');
        }} else if (nodes.length !== 1) {{
          gateFail(`Package A requires exactly one rendered data-package-state block, found ${{nodes.length}}`);
        }} else if (nodes[0].getAttribute('data-package-state') !== state) {{
          gateFail(`rendered Package A state does not match frozen state ${{state}}`);
        }} else if (state === 'breathing' && !near(getComputedStyle(nodes[0]).paddingBottom, 34)) {{
          gateFail('Package A breathing state requires 34px computed padding-bottom');
        }} else if (state === 'edge') {{
          const auth = decision && decision.edge_authorization;
          if (!auth || auth.source !== 'user-current-turn' || !String(auth.quote || '').trim())
            gateFail('Package A edge state requires a frozen user-current-turn quote');
        }}
      }}
    }} else if (assertion.type === 'notice-required-refund-tail') {{
      if (nodes.length !== 1) {{
        gateFail(`mandatory notice refund rule requires exactly one list, found ${{nodes.length}}`);
      }} else {{
        const items = [...nodes[0].querySelectorAll(assertion.item_selector || ':scope > .item')]
          .filter(node => {{
            const rect = node.getBoundingClientRect();
            const style = getComputedStyle(node);
            return style.display !== 'none' && style.visibility !== 'hidden' && Number(style.opacity) > 0 && rect.width > 0 && rect.height > 0;
          }});
        const last = items[items.length - 1];
        const tag = last && last.querySelector(assertion.tag_selector || '.tag');
        const content = last && last.querySelector(assertion.content_selector || '.content');
        const normalize = value => String(value || '').replace(/\\s+/g, '').replace(/。$/, '');
        if (!last) {{
          gateFail('purchase notice must contain at least one visible item');
        }} else if (!tag || normalize(tag.textContent) !== normalize(assertion.required_tag)) {{
          gateFail(`last purchase-notice item must be ${{assertion.required_tag}}`);
        }} else if (!content || !normalize(content.textContent).endsWith(normalize(assertion.required_content))) {{
          gateFail('last refund-rule content is missing the mandatory fixed sentence');
        }}
      }}
    }} else if (assertion.type === 'module-direct-children-closed') {{
      if (nodes.length !== 1) {{
        gateFail(`closed module requires exactly one root, found ${{nodes.length}}`);
      }} else {{
        const allowed = assertion.allowed_direct_children || [];
        const extras = [...nodes[0].children].filter(child => !allowed.some(selector => child.matches(selector)));
        if (extras.length)
          gateFail(`unplanned direct child is forbidden: ${{extras[0].tagName.toLowerCase()}}.${{String(extras[0].className || '').trim().replace(/\\s+/g, '.')}}`);
      }}
    }} else if (assertion.type === 'html-hero-highlight-order') {{
      for(const group of nodes) {{
        const tags=[...group.children];if(tags.length!==3)continue;
        const sizes=tags.map(n=>[...(n.querySelector('.hero__highlight-cn')?.textContent||'').replace(/[^\p{{L}}\p{{N}}]/gu,'')].length);
        const best=Math.min(Math.abs(sizes[0]-sizes[1]),Math.abs(sizes[0]-sizes[2]),Math.abs(sizes[1]-sizes[2]));
        if(Math.abs(sizes[0]-sizes[2])!==best)gateFail('Layout01 closest-length highlights must occupy the two sides');
      }}
    }} else if (assertion.type === 'html-hero-title-count') {{
      for(const hero of nodes) {{
        const title=hero.querySelector('.hero__frame-title');
        if(!title||!/^[㐀-鿿]{{2}}·?[㐀-鿿]{{2}}$/.test(title.textContent))gateFail('Layout01 requires four Han characters with optional central middle dot');
      }}
    }} else if (assertion.type === 'html-hero-layout08') {{
      for(const hero of nodes){{
        const title=hero.querySelector('.hero08__title'),text=hero.querySelector('.hero08__title-text'),ls=[...hero.querySelectorAll('.hero08__title-line')],canvas=hero.querySelector('.hero08__canvas'),offer=hero.querySelector('.hero08__offer');
        if(!title||!text||!canvas||!offer){{gateFail('Layout08 structure missing');continue;}}
        const scale=canvas.getBoundingClientRect().width/790;
        if(ls.length<1||ls.length>2)gateFail('Layout08 requires one or two title lines');
        if(!hero.dataset.visibleTitle||ls.map(n=>n.textContent).join('')!==hero.dataset.visibleTitle||text.textContent!==hero.dataset.visibleTitle)gateFail('Layout08 title mismatch');
        for(const n of ls){{
          if(!n.textContent.trim()||[...new Intl.Segmenter('zh',{{granularity:'grapheme'}}).segment(n.textContent)].length>7)gateFail('Layout08 max 7 characters per line');
          if(n.querySelector('br')||n.getBoundingClientRect().height>parseFloat(getComputedStyle(n).lineHeight)*scale+1)gateFail('Layout08 unintended title wrap');
          if(n.getBoundingClientRect().width>650*scale+.5)gateFail('Layout08 title overflow');
          if(['fontSize','fontWeight','fontFamily'].some(k=>getComputedStyle(n)[k]!==getComputedStyle(title)[k]))gateFail('Layout08 title hierarchy differs');
        }}
        if(parseFloat(getComputedStyle(title).fontSize)<72)gateFail('Layout08 title too small');
        if(ls.length===2&&parseFloat(getComputedStyle(title).fontSize)>100)gateFail('Layout08 two-line title max 100px');
        if(ls.length===2&&title.getBoundingClientRect().height>216*scale+.5)gateFail('Layout08 two-line title max height 216px');
        if(offer.getBoundingClientRect().top<title.getBoundingClientRect().bottom+15*scale)gateFail('Layout08 title price gap');
        const mode=hero.dataset.bottomFade,fade=hero.querySelector('.hero08__fade');
        if(!['on','off'].includes(mode)||!fade||(mode==='off')!==(getComputedStyle(fade).display==='none'))gateFail('Layout08 fade mode mismatch');
        else if(mode==='on'&&(!getComputedStyle(fade).backgroundImage.includes('linear-gradient')||getComputedStyle(fade).visibility==='hidden'||Number(getComputedStyle(fade).opacity)===0))gateFail('Layout08 fade mode mismatch');
        if(hero.dataset.layoutStatus!=='ready'||!window.HeroLayout08)gateFail('Layout08 runtime missing or failed');
      }}
    }} else if (assertion.type === 'html-hero-layout07') {{
      for(const hero of nodes){{
        const rect=hero.getBoundingClientRect(),art=hero.querySelector('.title-art'),badge=hero.querySelector('.exchange');
        if(Math.abs(rect.width-790)>1||Math.abs(rect.height-1092)>1)gateFail('Layout07 canvas must be 790x1092');
        if(!art||art.querySelectorAll('[data-title-slot^="char-"]').length!==4)gateFail('Layout07 requires four title slots');
        if(hero.dataset.offerMode!=='exchange'&&badge)gateFail('Layout07 single-property must omit exchange badge');
        if(hero.dataset.offerMode==='exchange'&&(!badge||!badge.textContent.trim()))gateFail('Layout07 exchange label missing');
        if(badge&&art){{
          const last=art.querySelector('[data-title-slot="char-3"]'),shi=art.querySelector('[data-title-slot="char-2"]');
          if(last&&shi){{const b=badge.getBoundingClientRect(),l=last.getBoundingClientRect(),t=shi.getBoundingClientRect();
            if(Math.abs(b.bottom-l.bottom)>2||Math.abs((b.left+b.width/2)-(t.left+t.width/2))>2)gateFail('Layout07 badge alignment differs');}}
          if(!getComputedStyle(badge).clipPath.startsWith('polygon'))gateFail('Layout07 badge cut corners missing');
        }}
        const number=hero.querySelector('.price .amount');
        if(!number||!getComputedStyle(number).fontFamily.includes('SiyinSong')||!document.fonts.check('62px SiyinSong'))gateFail('Layout07 numeral font missing');
        const city=hero.querySelector('.location .city'),divider=hero.querySelector('.location-divider');
        if(!city||!divider||Math.abs(parseFloat(getComputedStyle(divider).width)-46)>1)gateFail('Layout07 city or diagonal divider missing');
        for(const el of hero.querySelectorAll('.title-art,.exchange,.location,.price,.highlights')){{const b=el.getBoundingClientRect();if(b.left<rect.left-1||b.right>rect.right+1||b.top<rect.top-1||b.bottom>rect.bottom+1)gateFail('Layout07 visible content exceeds canvas');}}
      }}
    }} else if (assertion.type === 'html-hero-layout06') {{
      for(const hero of nodes){{
        const slot=k=>hero.querySelector('[data-slot="'+k+'"]'),svg=hero.querySelector('svg'),title=slot('title'),bar=slot('price-bar');
        if(!svg||svg.getAttribute('viewBox')!=='0 0 750 1000'||hero.dataset.ready!=='true')gateFail('Layout06 canvas or runtime missing');
        const lines=title?[...title.querySelectorAll('tspan')]:[];
        if(lines.length!==2||lines.map(n=>n.textContent.trim()).join('').replace(/\s/g,'')!==String(hero.dataset.visibleTitle||'').replace(/\s/g,''))gateFail('Layout06 title mismatch');
        for(const n of lines){{const b=n.getBBox();if(b.x<70||b.x+b.width>680)gateFail('Layout06 title exceeds title area');}}
        if(!bar){{gateFail('Layout06 price missing');continue;}}
        const paths=[...bar.querySelectorAll(':scope > path')],duration=slot('duration'),price=slot('price'),unit=slot('unit');
        if(paths.length!==2||!duration||!price||!unit){{gateFail('Layout06 price structure missing');continue;}}
        const a=paths[0].getBBox(),b=paths[1].getBBox(),t=price.parentElement,lw=b.x,rw=b.width;
        if(Math.abs(a.x)>.1||Math.abs(a.width-lw-12)>.1||Math.abs(a.height-49)>.1||Math.abs(b.height-49)>.1||!['rgb(0, 0, 0)','rgb(21, 21, 21)'].includes(getComputedStyle(paths[0]).fill))gateFail('Layout06 price underlay geometry mismatch');
        if(parseFloat(getComputedStyle(price).fontSize)!==34||parseFloat(getComputedStyle(unit).fontSize)!==22||parseFloat(getComputedStyle(price).letterSpacing)!==2)gateFail('Layout06 price typography mismatch');
        if(t!==unit.parentElement||t.getAttribute('text-anchor')!=='middle'||Math.abs(Number(t.getAttribute('x'))-lw-rw/2)>.1||duration.getAttribute('text-anchor')!=='middle'||Math.abs(Number(duration.getAttribute('x'))-lw/2)>.1)gateFail('Layout06 price text not centered');
        const measure=(node,change)=>{{const c=node.cloneNode(true);c.style.visibility='hidden';bar.append(c);change(c);const w=c.getComputedTextLength();c.remove();return w}};
        const lp=(120-measure(duration,n=>n.textContent='3天2晚'))/2,rp=(150-measure(t,n=>n.querySelector('[data-slot="price"]').textContent='2490'))/2;
        if(Math.abs(lw-duration.getComputedTextLength()-lp*2)>.5||Math.abs(rw-t.getComputedTextLength()-rp*2)>.5)gateFail('Layout06 reference padding mismatch');
        const br=bar.getBoundingClientRect(),hr=hero.getBoundingClientRect();if(br.left<hr.left||br.right>hr.right||Math.abs((br.left+br.right)/2-(hr.left+hr.right)/2)>1)gateFail('Layout06 bar overflow or off center');
        const labels=[...hero.querySelectorAll('[data-slot^="highlight-"]')];
        if(!Number.isInteger(Number(hero.dataset.highlightCount))||labels.length!==Number(hero.dataset.highlightCount))gateFail('Layout06 sourced highlight count mismatch');
        const groups=[];
        for(const n of labels){{
          if(!n.textContent.trim()||n.querySelector('tspan'))gateFail('Layout06 highlights must be single line');
          const g=n.parentElement,ps=[...g.querySelectorAll('text[font-size="64"]')];if(ps.length!==2){{gateFail('Layout06 highlight parentheses missing');continue;}}
          const l=ps[0].getBBox(),r=ps[1].getBBox(),tb=n.getBBox();
          if(tb.x<l.x+l.width-1||tb.x+tb.width>r.x+1||Math.abs(tb.x+tb.width/2-(l.x+l.width+r.x)/2)>1||Math.abs(tb.y+tb.height/2-l.y-l.height/2)>1)gateFail('Layout06 highlight text not centered');
          groups.push(g.getBoundingClientRect());
        }}
        if(groups.length){{const left=Math.min(...groups.map(b=>b.left)),right=Math.max(...groups.map(b=>b.right));if(left<hr.left||right>hr.right||Math.abs((left+right)/2-(hr.left+hr.right)/2)>1)gateFail('Layout06 highlight groups overflow or off center');}}
        if(!slot('location')||!slot('photo')||!hero.querySelector('#street-top')||!hero.querySelector('#street-bottom'))gateFail('Layout06 source layers missing');
        const parent=hero.parentElement.getBoundingClientRect();if(Math.abs(hr.width/hr.height-.75)>.002||Math.abs(hr.width-Math.min(790,parent.width))>1)gateFail('Layout06 must fill container up to 790px');
      }}
    }} else if (assertion.type === 'html-hero-layout05') {{
      for(const hero of nodes){{
        const get=id=>hero.querySelector('[id="'+id+'"]'),title=get('text-ifwaaxh70h-7');
        const text=title?.textContent.trim()||'';
        const exchange=hero.dataset.layoutVariant==='tongdui-two-line';
        const mixedSingle=hero.dataset.layoutVariant==='mixed-single-line';
        const longName=hero.dataset.layoutVariant==='long-name-two-line';
        const mixed=/^(?=.{{2,60}}$)(?=.*[A-Za-z㐀-鿿])[A-Za-z0-9㐀-鿿]+(?:[ ·&・-][A-Za-z0-9㐀-鿿]+)*$/;
        if(((exchange||mixedSingle||longName)?!mixed.test(text):(!/^[㐀-鿿]+(?:·[㐀-鿿]+)*$/.test(text)||(text.match(/[㐀-鿿]/g)||[]).length<5))||text!==hero.dataset.visibleTitle)gateFail('Layout05 title does not match its variant');
        if(mixedSingle&&(title?.querySelectorAll('tspan').length!==1||hero.dataset.scopeTitle||hero.querySelector('[data-title-role="exchange-scope"]')))gateFail('Layout05 single-line title must not split into a scope subtitle');
        if(exchange){{
          const scope=get('momoo-exchange-title'),paint=hero.querySelector('[data-title-role="exchange-scope"]');
          if(!scope||!paint||!mixed.test(scope.textContent.trim())||scope.textContent.trim()!==hero.dataset.scopeTitle)gateFail('Layout05 exchange scope title mismatch');
          else{{const z=Number(scope.getAttribute('font-size'))/Number(title.getAttribute('font-size'));if(z<.6||z>.85||scope.getComputedTextLength()>651)gateFail('Layout05 scope title size unresolved');}}
          const titlePaint=get('未迟·山下四时'),pricePaint=get('888')?.parentElement;
          if(paint&&titlePaint&&pricePaint){{const a=titlePaint.getBoundingClientRect(),b=paint.getBoundingClientRect(),c=pricePaint.getBoundingClientRect();if(b.top<a.bottom-1||c.top<b.bottom-1)gateFail('Layout05 two-line title or price overlaps');}}
          const shadow=get('scope-glyph-shadow');if(!shadow||shadow.querySelector('feGaussianBlur')?.getAttribute('in')!=='SourceAlpha')gateFail('Layout05 scope shadow must follow glyph alpha');
          const curve=get('路径'),number=get('888');if(!curve||curve.getAttribute('stroke-width')!=='6'||[...hero.querySelectorAll('#linearGradient-ifwaaxh70h-4 stop')].some(n=>n.getAttribute('stop-color')!==number?.getAttribute('fill')))gateFail('Layout05 exchange curve style mismatch');
        }}
        if(!title||Math.max(...[...title.querySelectorAll('tspan')].map(n=>n.getComputedTextLength()))>651||Number(title.getAttribute('font-size'))<36)gateFail('Layout05 title exceeds supported width');
        if(longName){{
          const lines=[...title.querySelectorAll('tspan')];
          if(lines.length!==2||lines.some(n=>!n.textContent.trim()))gateFail('Layout05 requires two name lines');
          else{{const a=getComputedStyle(lines[0]),b=getComputedStyle(lines[1]);for(const key of ['fontFamily','fontSize','fontWeight','letterSpacing','fill','filter'])if(a[key]!==b[key])gateFail('Layout05 name lines must share '+key);if(lines[1].getBoundingClientRect().top<lines[0].getBoundingClientRect().bottom-1)gateFail('Layout05 name lines overlap');}}
        }}
        if(hero.dataset.ready!=='true'||hero.dataset.titleReview||hero.dataset.highlightReview)gateFail('Layout05 layout unresolved');
        const price=['1-2晚','888','元起'].map(get);
        if(price.some(n=>!n))gateFail('Layout05 price missing');
        else{{const boxes=price.map(n=>n.getBBox());if(boxes.slice(1).some((b,i)=>Math.abs(b.x-boxes[i].x-boxes[i].width-3)>1))gateFail('Layout05 price gaps must be 3px');
        const band=hero.querySelector('[data-price-band]');if(!band||Math.abs(Number(band.getAttribute('width'))-(boxes[2].x+boxes[2].width-boxes[0].x+24))>1)gateFail('Layout05 price gradient width mismatch');}}
        const ens=[...hero.querySelectorAll('.highlight-en')];if(ens.length!==3)gateFail('Layout05 requires three paired highlights');
        for(const en of ens){{if(Math.abs(Number(getComputedStyle(en).opacity)-Number(cfg.hero_english_opacity))>.01)gateFail('Layout05 English opacity differs from default or authorized override');}}
        const stops=[...hero.querySelectorAll('#price-band-gradient stop')];if(stops.length!==3||stops.some((n,i)=>Math.abs(Number(getComputedStyle(n).stopOpacity)-(exchange?[.60,.40,0]:[.38,.22,0])[i])>.001))gateFail('Layout05 price gradient mismatch');
      }}
    }} else if (assertion.type === 'html-hero-layout04') {{
      for(const hero of nodes){{
        const glyphs=[...hero.querySelectorAll('[data-title-index]:not([filter])')].sort((a,b)=>Number(a.dataset.titleIndex)-Number(b.dataset.titleIndex));
        const title=glyphs.map(n=>n.textContent.trim()).join('');
        if(!/^[㐀-鿿]{{3}}$/.test(title)||title!==hero.dataset.visibleTitle||hero.dataset.titleCount!=='3')gateFail('Layout04 requires three matching visible title glyphs');
        for(const g of glyphs){{const blur=hero.querySelector('[data-title-index="'+g.dataset.titleIndex+'"][filter]');if(!blur||blur.textContent.trim()!==g.textContent.trim())gateFail('Layout04 title trail mismatch');}}
        if(hero.dataset.ready!=='true')gateFail('Layout04 runtime not ready');
        if(hero.dataset.highlightReview)gateFail('Layout04 highlight exceeds photo allowance');
        const get=id=>hero.querySelector('[id="'+id+'"]');
        const price=['头图-晚数','头图-价格','元起'].map(get);
        if(price.some(n=>!n))gateFail('Layout04 price missing');
        else{{const boxes=price.map(n=>n.getBBox());if(boxes.slice(1).some((b,i)=>Math.abs(b.x-boxes[i].x-boxes[i].width-3)>1))gateFail('Layout04 price gaps must be 3px');}}
        for(const id of ['oriental-esthetics','scenic-area','no-markup','YUNNAN·LIJIANG']){{const n=get(id);if(!n||Math.abs(Number(getComputedStyle(n).opacity)-.6)>.01)gateFail('Layout04 English opacity must be .6');}}
        const logo=hero.querySelector('.hero-logo');if(!logo||!logo.complete||!logo.naturalWidth)gateFail('Layout04 logo missing');
        if(!near(getComputedStyle(hero).height,1000,1)||!near(getComputedStyle(hero).width,790,1))gateFail('Layout04 canvas must be 790x1000');
      }}
    }} else if (assertion.type === 'html-hero-layout03') {{
      for(const hero of nodes){{
        const count=Number(hero.dataset.titleCount),title=hero.dataset.visibleTitle||'';
        if(![4,5].includes(count)||Array.from(title).length!==count)gateFail('Layout03 title count mismatch');
        const svg=hero.querySelector('svg');
        if(!svg||svg.getBoundingClientRect().width<10){{gateFail('Layout03 visible title SVG missing');continue;}}
        if(count===4&&svg.querySelectorAll('g[transform] path').length<8){{
          const glyphs=[...svg.querySelectorAll('g[transform] text')].filter(n=>!n.hasAttribute('filter')).map(n=>n.textContent.trim());
          if(glyphs.length!==4||[...glyphs].sort().join('')!==[...title].sort().join(''))gateFail('Layout03 four visible glyphs missing or mismatched');
        }}
        if(count===5){{
          const letters=[...svg.querySelectorAll('text')].filter(n=>n.parentElement.parentElement?.getAttribute('font-size'));
          const clear=letters.filter(n=>!n.hasAttribute('filter')).map(n=>n.textContent.trim());
          if(clear.length!==5||[...clear].sort().join('')!==[...title].sort().join(''))gateFail('Layout03 five visible glyphs must match title');
        }}
        if(!svg.querySelector('feGaussianBlur'))gateFail('Layout03 title blur missing');
        if(!near(getComputedStyle(hero).height,1100,1))gateFail('Layout03 canvas height mismatch');
      }}
    }} else if (assertion.type === 'html-hero-layout02') {{
      for (const hero of nodes) {{
        const upper=hero.querySelector('.character.first'),lower=hero.querySelector('.character.last');
        if(!upper||!lower){{gateFail('Layout02 title missing');continue;}}
        const title=upper.textContent+lower.textContent,count=Array.from(title).length;
        if(!/^[㐀-鿿]{{2,3}}$/.test(title)||String(count)!==hero.dataset.titleCount)gateFail('Layout02 invalid title count');
        if(!near(getComputedStyle(lower).fontSize,count===3?140:160))gateFail('Layout02 title font size');
        if(count===3){{
          const letters=[...upper.children];
          if(letters.length!==2||getComputedStyle(upper).flexDirection!=='column')gateFail('Layout02 upper pair must be vertical');
          const scale=hero.getBoundingClientRect().width/790*.85;
          const c=document.createElement('canvas').getContext('2d');
          const ink=n=>{{const s=getComputedStyle(n),r=n.getBoundingClientRect();c.font=s.fontWeight+' '+s.fontSize+' '+s.fontFamily;const m=c.measureText(n.textContent);const base=(parseFloat(s.lineHeight)-m.fontBoundingBoxAscent-m.fontBoundingBoxDescent)/2+m.fontBoundingBoxAscent;return {{top:r.top/scale+base-m.actualBoundingBoxAscent,bottom:r.top/scale+base+m.actualBoundingBoxDescent}};}};
          const mid=[...hero.querySelectorAll('.hotel,.english,.place')].filter(n=>n.textContent.trim()).map(ink);
          const above=Math.min(...mid.map(x=>x.top))-ink(upper.lastElementChild||upper).bottom;
          const below=ink(lower).top-Math.max(...mid.map(x=>x.bottom));
          if(!near(above,24,1)||!near(below,24,1))gateFail('Layout02 equal glyph gaps must be 24px');
          const group=hero.querySelector('.title-group');
          if(!group)gateFail('Layout02 title group missing');
          else {{const gs=getComputedStyle(group),matrix=new DOMMatrix(gs.transform);
            if(!near(matrix.m42,-50,.1)||!near(matrix.a,.85,.001)||!near(matrix.d,.85,.001)||gs.transformOrigin!=='395px 410px')gateFail('Layout02 title group requires 85% scale, -50px offset and 395px 410px origin');}}
          if(!near(getComputedStyle(hero.querySelector('.highlights')).top,825,.1))gateFail('Layout02 highlights top must be 825px');
        }}
      }}
    }} else if (assertion.type === 'html-hero-layout01') {{
      for(const hero of nodes) {{
        const rect=hero.getBoundingClientRect(), title=hero.querySelector('.hero__frame-title');
        if(!near(rect.width,790)||!near(rect.height,1041))gateFail('Layout01 canvas must be 790x1041');
        if(!title){{gateFail('Layout01 title missing');continue;}}
        const ts=getComputedStyle(title),tr=title.getBoundingClientRect();
        if(tr.width>600.5||parseFloat(ts.fontSize)>120||parseFloat(ts.fontSize)<64)gateFail('Layout01 title does not fit its 600px range');
        const chars=[...title.children];
        for(let i=1;i<chars.length;i++)if(chars[i].getBoundingClientRect().left<chars[i-1].getBoundingClientRect().right-.5)gateFail('Layout01 title glyph slots overlap');
        const lines=[...hero.querySelectorAll('.hero__line')];
        if(lines.length!==4||lines.some(n=>{{const r=n.getBoundingClientRect();return r.width<=0||r.height<=0}}))gateFail('Layout01 requires four measured rules');
        if(getComputedStyle(hero).getPropertyValue('--rule').trim()!==getComputedStyle(hero).getPropertyValue('--ink').trim())gateFail('Layout01 rules must match title ink');
        const addr=hero.querySelector('.hero__frame-loc');
        if(!addr)gateFail('Layout01 location missing');
        else{{const a=getComputedStyle(addr);if(!near(a.fontSize,28)||!near(a.lineHeight,28)||a.fontWeight!=='400'||!a.fontFamily.includes('PingFang SC')||a.color!=='rgb(255, 255, 255)'||a.opacity!=='1'||a.textShadow!=='none'||a.filter!=='none')gateFail('Layout01 location requires opaque white PingFang SC Regular 28px/1 without shadow/filter');}}
        const hg=hero.querySelector('.hero__highlights');
        if(hg){{const hr=hg.getBoundingClientRect();if(hr.bottom>rect.bottom+.5||hr.top<rect.top-.5||hr.left<rect.left-.5||hr.right>rect.right+.5)gateFail('Layout01 highlights exceed canvas bounds');}}

        const logo=hero.querySelector('.hero__logo');
        if(!logo)gateFail('Layout01 logo missing');
        else{{const lr=logo.getBoundingClientRect();if(!near(lr.left-rect.left,32)||!near(lr.top-rect.top,32)||!near(lr.width,156)||!near(lr.height,39))gateFail('Layout01 logo geometry differs');}}
        const parts=[...hero.querySelectorAll('.hero__price > span,.hero__price > strong')];
        const ctx=document.createElement('canvas').getContext('2d');
        const bottoms=parts.map(n=>{{const st=getComputedStyle(n),r=n.getBoundingClientRect();ctx.font=`${{st.fontWeight}} ${{st.fontSize}} ${{st.fontFamily}}`;const m=ctx.measureText(n.textContent);return r.top+(parseFloat(st.lineHeight)-m.fontBoundingBoxAscent-m.fontBoundingBoxDescent)/2+m.fontBoundingBoxAscent+m.actualBoundingBoxDescent;}});
        if(parts.length!==3||Math.max(...bottoms)-Math.min(...bottoms)>1)gateFail('Layout01 price glyph bottoms must align');
        const tags=[...hero.querySelectorAll('.hero__highlights > div')];
        if(![0,3].includes(tags.length))gateFail('Layout01 supports approved three-item or omitted highlight variant');
        for(const en of hero.querySelectorAll('.hero__highlight-en'))if(!near(getComputedStyle(en).opacity,.6))gateFail('Layout01 English subtitle opacity must be .6');
        if(document.documentElement.dataset.heroReady!=='true')gateFail('Layout01 measured runtime did not complete');
      }}
    }} else if (assertion.type === 'hero-ruled-overlay') {{
      const ruledFrame = document.querySelector(assertion.frame_selector || '.hero__frame .rule-frame');
      const extensions = [...document.querySelectorAll(assertion.extension_selector || '.hero__frame .rule-extension')];
      const address = document.querySelector(assertion.address_selector || '.hero__frame-address');
      const selectedLayout = String((cfg.preflight.hero_topbar && cfg.preflight.hero_topbar.layout_id) || '');
      const ruledLayoutSelected = selectedLayout === 'natural-retreat__subject-center__ruled-title-editorial';
      const active = ruledLayoutSelected || Boolean(ruledFrame || extensions.length || address);
      if (active) {{
        if (!ruledFrame || extensions.length !== 4 || !address) {{
          gateFail('ruled Hero requires one frame, four extensions and one visible layout address');
        }} else {{
          const frameStyle = getComputedStyle(ruledFrame);
          const frameColor = frameStyle.stroke;
          const expectedWidth = Number(assertion.stroke_width_px || 1.5);
          if (!near(frameStyle.strokeWidth, expectedWidth) || frameStyle.fill !== 'none')
            gateFail(`ruled Hero frame must be a closed ${{expectedWidth}}px no-fill path`);
          const addressStyle = getComputedStyle(address);
          const addressRect = address.getBoundingClientRect();
          if (!near(addressStyle.fontSize, Number(assertion.address_font_size_px || 22)) ||
              addressStyle.fontWeight !== '400' || addressStyle.color !== frameColor ||
              addressStyle.display === 'none' || addressStyle.visibility === 'hidden' ||
              Number(addressStyle.opacity) <= 0 || addressRect.width <= 0 || addressRect.height <= 0)
            gateFail('ruled Hero visible address must be 22px/400, visible and the same color as the frame');
          const heroRect = nodes[0].getBoundingClientRect();
          const frameRect = ruledFrame.getBoundingClientRect();
          const ruledPlan = cfg.preflight.hero_ruled_overlay || {{}};
          const titleBbox = ruledPlan.title_bbox_px;
          if (!Array.isArray(titleBbox) || titleBbox.length !== 4 || titleBbox.some(value => !Number.isFinite(Number(value)))) {{
            gateFail('ruled Hero requires preflight.hero_ruled_overlay.title_bbox_px=[x0,y0,x1,y1] from the current visible title measurement');
          }} else {{
            const scale = heroRect.width / 1024;
            const localFrame = {{left:frameRect.left-heroRect.left, top:frameRect.top-heroRect.top, right:frameRect.right-heroRect.left, bottom:frameRect.bottom-heroRect.top}};
            const localTitle = {{left:Number(titleBbox[0])*scale, top:Number(titleBbox[1])*scale, right:Number(titleBbox[2])*scale, bottom:Number(titleBbox[3])*scale}};
            const gaps = [localTitle.left-localFrame.left, localTitle.top-localFrame.top, localFrame.right-localTitle.right, localFrame.bottom-localTitle.bottom];
            const minGap = Number((assertion.frame_gap_px_at_1024 || {{}}).min ?? 0) * scale;
            const maxGap = Number((assertion.frame_gap_px_at_1024 || {{}}).max ?? 0) * scale;
            const geomTolerance = Math.max(.8, scale * .75);
            if (gaps.some(gap => gap < minGap-geomTolerance || gap > maxGap+geomTolerance))
              gateFail(`ruled Hero frame must directly touch the current title bbox with zero visible whitespace; got side gaps ${{gaps.map(v => v.toFixed(2)).join('/')}}px`);
            const addressRightGap = localFrame.right - (addressRect.right - heroRect.left);
            const addressBottomGap = localFrame.top - (addressRect.bottom - heroRect.top);
            const expectedRightGap = Number(assertion.address_right_gap_px_at_1024 || 18) * scale;
            const expectedBottomGap = Number(assertion.address_bottom_gap_px_at_1024 || 11) * scale;
            const addressTolerance = Number(assertion.gap_tolerance_px_at_1024 || 2) * scale + .8;
            if (!near(addressRightGap, expectedRightGap, addressTolerance) || !near(addressBottomGap, expectedBottomGap, addressTolerance))
              gateFail(`ruled Hero address must derive from the current frame right/top edges; got right/bottom gaps ${{addressRightGap.toFixed(2)}}/${{addressBottomGap.toFixed(2)}}px`);
          }}
          for (const extension of extensions) {{
            const style = getComputedStyle(extension);
            const stroke = extension.getAttribute('stroke') || '';
            const match = stroke.match(/^url\(#([^)]+)\)$/);
            const gradient = match && document.getElementById(match[1]);
            const stops = gradient ? [...gradient.querySelectorAll('stop')] : [];
            const firstStyle = stops[0] && getComputedStyle(stops[0]);
            const lastStyle = stops[stops.length - 1] && getComputedStyle(stops[stops.length - 1]);
            const firstOpacity = firstStyle ? Number(firstStyle.stopOpacity) : NaN;
            const lastOpacity = lastStyle ? Number(lastStyle.stopOpacity) : NaN;
            if (!near(style.strokeWidth, expectedWidth) || !gradient || gradient.getAttribute('gradientUnits') !== 'userSpaceOnUse' ||
                stops.length !== 2 || firstStyle.stopColor !== frameColor || lastStyle.stopColor !== frameColor ||
                !near(firstOpacity, 1) || !near(lastOpacity, 0)) {{
              gateFail('each ruled Hero extension must be 1.5px, userSpaceOnUse and fade from the frame color opacity 1 to the same color opacity 0');
              break;
            }}
          }}
        }}
      }}
    }} else if (assertion.type === 'hero-finished-bitmap-fit') {{
      const heroImage = cfg.preflight.hero_image || {{}};
      if (heroImage.mode === 'finished-bitmap') {{
        if (nodes.length !== 1) {{
          gateFail(`finished-bitmap Hero requires exactly one ${{assertion.selector}} node`);
        }} else {{
          const sourceWidth = Number(heroImage.source_width);
          const sourceHeight = Number(heroImage.source_height);
          const renderWidth = Number(heroImage.render_width);
          const renderHeight = Number(heroImage.render_height);
          const rect = nodes[0].getBoundingClientRect();
          const sourceRatio = sourceWidth / sourceHeight;
          const plannedRatio = renderWidth / renderHeight;
          const actualRatio = rect.width / rect.height;
          const tolerance = Number(assertion.aspect_tolerance || 0.001);
          if (!(sourceWidth > 0 && sourceHeight > 0 && renderWidth > 0 && renderHeight > 0))
            gateFail('finished-bitmap Hero dimensions must all be positive');
          else if (heroImage.fit_mode !== 'exact' && !heroImage.crop_authorized)
            gateFail('finished-bitmap Hero fit_mode must be exact unless crop_authorized records explicit user permission');
          else if (heroImage.fit_mode === 'exact' && (Math.abs(sourceRatio - plannedRatio) > tolerance || Math.abs(sourceRatio - actualRatio) > tolerance))
            gateFail(`finished-bitmap Hero aspect mismatch: source=${{sourceRatio.toFixed(6)}} plan=${{plannedRatio.toFixed(6)}} actual=${{actualRatio.toFixed(6)}}`);
        }}
      }}
    }} else if (assertion.type === 'image-crop-budget') {{
      if (!nodes.length && required) gateFail(`required selector ${{assertion.selector}} is missing`);
      const maxVertical = Number(assertion.max_vertical_crop ?? 0.2);
      for (const node of nodes) {{
        const rect = node.getBoundingClientRect();
        const imageWidth = Number(node.dataset.sourceWidth || node.naturalWidth);
        const imageHeight = Number(node.dataset.sourceHeight || node.naturalHeight);
        if (!(rect.width > 0 && rect.height > 0 && imageWidth > 0 && imageHeight > 0)) {{
          gateFail(`cannot measure image crop: ${{node.currentSrc || node.getAttribute('src') || assertion.selector}}; loaded=${{node.complete}}, natural=${{node.naturalWidth}}x${{node.naturalHeight}}, frame=${{rect.width}}x${{rect.height}}`);
          break;
        }}
        const frameRatio = rect.width / rect.height;
        const imageRatio = imageWidth / imageHeight;
        const verticalCrop = frameRatio > imageRatio ? 1 - imageRatio / frameRatio : 0;
        if (verticalCrop > maxVertical + 0.001) {{
          gateFail(`vertical crop ${{(verticalCrop * 100).toFixed(1)}}% exceeds ${{(maxVertical * 100).toFixed(1)}}% for ${{node.getAttribute('src') || assertion.selector}}`);
          break;
        }}
      }}
    }} else if (assertion.type === 'room-meta-order') {{
      if (!nodes.length && required) gateFail(`required selector ${{assertion.selector}} is missing`);
      const pattern = new RegExp(assertion.pattern || '^.+｜.+m²$');
      for (const node of nodes) {{
        const value = (node.textContent || '').trim();
        if (!pattern.test(value)) {{
          gateFail(`room meta must map semantic slots as 床型｜面积, got ${{value}}`);
          break;
        }}
      }}
    }} else if (assertion.type === 'package-a-room-fit') {{
      const groups = new Map();
      for (const name of nodes) {{
        if(!name.closest('[data-layout="A"],[data-package-family^="A-"],.card__col'))continue;
        const root=name.closest('[data-package-group]')||name.closest('[data-layout="A"]')||name.closest('.card');
        if(!root){{gateFail('room text has no Package A group');continue;}}
        if(!groups.has(root))groups.set(root,[]);groups.get(root).push(name);
      }}
      for(const [root,names] of groups) {{
        const actual=names.map(n=>parseFloat(getComputedStyle(n).fontSize));
        const saved=names.map(n=>[n.style.getPropertyValue('font-size'),n.style.getPropertyPriority('font-size')]);
        let expected=null;
        try {{
          for(const size of [28,26,24]) {{
            names.forEach(n=>n.style.setProperty('font-size',size+'px','important'));
            const fits=names.every(n=>{{
              const p=n.parentElement,ps=getComputedStyle(p),ns=getComputedStyle(n);
              const width=p.clientWidth-parseFloat(ps.paddingLeft)-parseFloat(ps.paddingRight)-parseFloat(ns.paddingLeft)-parseFloat(ns.paddingRight);
              return [...n.children].every(line=>{{const range=document.createRange();range.selectNodeContents(line);return range.getBoundingClientRect().width<=width+0.25;}});
            }});
            if(fits){{expected=size;break;}}
          }}
        }} finally {{names.forEach((n,i)=>{{const [v,p]=saved[i];if(v)n.style.setProperty('font-size',v,p);else n.style.removeProperty('font-size');}});}}
        if(expected===null||actual.some(size=>size!==expected))gateFail(`Package A requires largest uniform fitting step; expected ${{expected??'overflow at 24px'}}, got ${{actual.join(',')}}`);
        if(root.dataset.packageRoomFitState==='overflow')gateFail('Package A room name still overflows at 24px');
      }}
    }} else if (assertion.type === 'package-l-room-fit') {{
      for(const box of nodes) {{
        const p=box.querySelector('p');if(!p){{gateFail('Layout L missing room text');continue;}}
        const actual=parseFloat(getComputedStyle(p).fontSize),saved=p.getAttribute('style');let expected=null;
        try {{for(const [size,line] of [[28,42],[26,40],[24,38]]) {{
          p.style.setProperty('font-size',size+'px','important');p.style.setProperty('line-height',line+'px','important');
          const width=Math.min(464,p.getBoundingClientRect().width,box.clientWidth),atoms=[...p.querySelectorAll('[data-room-name]')];
          if(atoms.length&&atoms.every(n=>n.getBoundingClientRect().width<=width+.25)&&p.scrollWidth<=width+1&&p.getBoundingClientRect().height<=box.clientHeight-24+.25){{expected=size;break;}}
        }}}} finally {{if(saved===null)p.removeAttribute('style');else p.setAttribute('style',saved);}}
        if(expected===null||actual!==expected||getComputedStyle(p).lineHeight!==({{28:'42px',26:'40px',24:'38px'}}[actual]))gateFail('PACKAGE-L-ROOM-FIT-035: wrong adaptive size or insufficient vertical air');
        if(box.dataset.roomFitState!=='ready')gateFail('Layout L adaptive runtime is not ready');
      }}
    }} else if (assertion.type === 'rooms-name-fit') {{
      if (!nodes.length && required) gateFail(`required selector ${{assertion.selector}} is missing`);
      const tolerance = Number(assertion.tolerance_px ?? 0.5);
      const minimumGap = Number(assertion.minimum_gap_px ?? 12);
      const sizes = assertion.sizes_px || [32, 30, 28, 26];
      const groupFits = new Map();
      for (const header of nodes) {{
        const name = header.querySelector(':scope > .room__name');
        const meta = header.querySelector(':scope > .room__meta');
        if (!name || !meta) {{ gateFail('room header requires name and metadata'); continue; }}
        const hs = getComputedStyle(header), ns = getComputedStyle(name), ms = getComputedStyle(meta);
        const h = header.getBoundingClientRect(), n = name.getBoundingClientRect(), m = meta.getBoundingClientRect();
        const actualSize = parseFloat(ns.fontSize);
        const left = h.left + parseFloat(hs.borderLeftWidth) + parseFloat(hs.paddingLeft);
        const right = h.right - parseFloat(hs.borderRightWidth) - parseFloat(hs.paddingRight);
        if (!sizes.includes(actualSize) || !near(ms.fontSize, 22)) {{
          gateFail('room name must use 32/30/28/26px and metadata must remain 22px'); continue;
        }}
        const textBounds = node => {{ const range = document.createRange(); range.selectNodeContents(node); const r=range.getBoundingClientRect(); if(!modernPoster)return r; const c=document.createElement('canvas').getContext('2d'),s=getComputedStyle(node); c.font=[s.fontWeight,s.fontSize,s.fontFamily].join(' ');const ink=c.measureText(node.textContent);return {{left:r.left-ink.actualBoundingBoxLeft,right:r.left+ink.actualBoundingBoxRight,width:ink.actualBoundingBoxLeft+ink.actualBoundingBoxRight}}; }};
        const nt = textBounds(name), mt = textBounds(meta);
        const stacked = cfg.rooms_two_line_authorized === true || (modernPoster && header.dataset.headerLines === "2");
        if (stacked) {{
          if (hs.flexDirection !== 'column' || hs.alignItems !== 'flex-start' || !near(hs.rowGap,12) ||
              ns.whiteSpace !== 'nowrap' || ms.whiteSpace !== 'nowrap' || Math.abs(m.top-n.bottom-12)>tolerance ||
              Math.abs(n.left-m.left)>tolerance || nt.left<left-tolerance || nt.right>right+tolerance ||
              mt.left<left-tolerance || mt.right>right+tolerance || nt.width>n.width+tolerance || mt.width>m.width+tolerance) {{
            gateFail('authorized two-line room header must retain two complete left-aligned lines, 12px gap and no overflow'); continue;
          }}
        }} else if (ns.whiteSpace !== 'nowrap' || Math.abs((n.top + n.bottom - m.top - m.bottom) / 2) > tolerance ||
            n.right + minimumGap > m.left + tolerance || nt.left < left - tolerance || mt.right > right + tolerance ||
            (!modernPoster && n.left < left - tolerance) || m.right > right + tolerance || nt.width > n.width + tolerance || mt.width > m.width + tolerance) {{
          gateFail('room header texts must fit one centered row inside padding with at least 12px gap'); continue;
        }}
        // Measure the real name in its current font; retain all source text and restore styles immediately.
        const previousSize = name.style.getPropertyValue('font-size');
        const previousPriority = name.style.getPropertyPriority('font-size');
        const previousTransition = name.style.getPropertyValue('transition');
        const transitionPriority = name.style.getPropertyPriority('transition');
        let expectedSize = null;
        try {{
          name.style.setProperty('transition', 'none', 'important');
          for (const size of sizes) {{
            name.style.setProperty('font-size', `${{size}}px`, 'important');
            if (textBounds(name).width + (stacked ? 0 : m.width + minimumGap) <= right - left + tolerance) {{ expectedSize = size; break; }}
          }}
        }} finally {{
          if (previousSize) name.style.setProperty('font-size', previousSize, previousPriority); else name.style.removeProperty('font-size');
          if (previousTransition) name.style.setProperty('transition', previousTransition, transitionPriority); else name.style.removeProperty('transition');
        }}
        if (stacked && cfg.rooms_group_uniform) {{
          const group=header.closest('.rooms') || header.parentElement;
          if(!groupFits.has(group))groupFits.set(group,[]);
          groupFits.get(group).push({{expectedSize,actualSize}});
        }} else if (expectedSize === null || actualSize !== expectedSize)
          gateFail(`use largest fitting name size: expected ${{expectedSize ?? 'user review (26px does not fit)'}}, got ${{actualSize}}px`);
      }}
      for(const values of groupFits.values()){{
        const expected=values.some(v=>v.expectedSize===null)?null:Math.min(...values.map(v=>v.expectedSize));
        if(expected===null||values.some(v=>v.actualSize!==expected))gateFail('two-line room group must use largest common fitting name size');
      }}
    }} else if (assertion.type === 'rooms-header-photo-align') {{
      if (!nodes.length && required) gateFail(`required selector ${{assertion.selector}} is missing`);
      const tolerance = Number(assertion.tolerance_px ?? 0.5);
      for (const room of nodes) {{
        const header = room.querySelector(assertion.header_selector || ':scope > .room__header');
        const photos = room.querySelector(assertion.photo_selector || ':scope > .room__photos');
        if (!header || !photos) continue;
        const h = header.getBoundingClientRect();
        const p = photos.getBoundingClientRect();
        if (Math.abs(h.left - p.left) > tolerance || Math.abs(h.right - p.right) > tolerance || Math.abs(h.width - p.width) > tolerance) {{
          gateFail(`room header/photo alignment mismatch: header left=${{h.left.toFixed(2)}} width=${{h.width.toFixed(2)}}; photos left=${{p.left.toFixed(2)}} width=${{p.width.toFixed(2)}}`);
          break;
        }}
      }}
    }} else if (assertion.type === 'rooms-computed-layout') {{
      if (!nodes.length && required) gateFail(`required selector ${{assertion.selector}} is missing`);
      const tolerance = Number(assertion.tolerance_px ?? 0.5);
      const nearPx = (actual, expected) => Math.abs(actual - expected) <= tolerance;
      for (const root of nodes) {{
        const cards = [...root.children].filter(node => node.matches('.room'));
        for (let index = 1; index < cards.length; index++) {{
          const previous = cards[index - 1].getBoundingClientRect();
          const current = cards[index].getBoundingClientRect();
          if (!nearPx(current.top - previous.bottom, modernPoster ? 40 : 60)) {{
            gateFail(`Rooms card gap differs from the style contract (modern 40px, default 60px), got ${{(current.top - previous.bottom).toFixed(2)}}px`);
            break;
          }}
        }}
        for (const room of cards) {{
          const header = room.querySelector(':scope > .room__header');
          const photos = room.querySelector(':scope > .room__photos');
          if (!header || !photos) {{ gateFail('every room requires direct header and photos children'); break; }}
          const headerStyle = getComputedStyle(header);
          const meta = header.querySelector(':scope > .room__meta');
          if (headerStyle.display !== 'flex' || headerStyle.justifyContent !== 'space-between' || (cfg.rooms_two_line_authorized ? (headerStyle.flexDirection !== 'column' || headerStyle.alignItems !== 'flex-start' || !nearPx(parseFloat(headerStyle.rowGap),12)) : (headerStyle.flexDirection !== 'row' || headerStyle.alignItems !== 'center'))) {{
            gateFail('room header computed layout must be flex / center / space-between'); break;
          }}
          if (!meta || !nearPx(parseFloat(getComputedStyle(meta).fontSize), 22)) {{
            gateFail(`room meta computed font-size must be 22px`); break;
          }}
          const headerRect = header.getBoundingClientRect();
          const photosRect = photos.getBoundingClientRect();
          if (!nearPx(photosRect.top - headerRect.bottom, 20)) {{
            gateFail(`room header-to-photos gap must be 20px, got ${{(photosRect.top - headerRect.bottom).toFixed(2)}}px`); break;
          }}
          const main = photos.querySelector(':scope > .room__main');
          const pair = photos.querySelector(':scope > .room__pair');
          const stack = photos.querySelector(':scope > .room__stack');
          if (stack) {{
            const images = [...stack.children];
            if (room.getAttribute('data-room-layout') !== 'stack' || main || pair || images.length !== 2 || stack.getAttribute('data-photo-orientation') !== 'landscape') {{
              gateFail('room stack requires exactly two landscape images in a dedicated stack carrier'); break;
            }}
            const a = images[0].getBoundingClientRect(), b = images[1].getBoundingClientRect();
            if (!nearPx(a.width,710) || !nearPx(b.width,710) || !nearPx(a.height,400) || !nearPx(b.height,400) || !nearPx(a.left,b.left) || !nearPx(b.top-a.bottom,12)) {{
              gateFail('room stack images must be 710x400px, vertically aligned and 12px apart'); break;
            }}
          }} else if (room.getAttribute('data-room-layout') === 'stack') {{
            gateFail('room stack is missing its direct stack carrier'); break;
          }}
          if (main) {{
            const rect = main.getBoundingClientRect();
            if (!nearPx(rect.width, 710) || !nearPx(rect.height, 400)) {{
              gateFail(`room main image must be 710x400px, got ${{rect.width.toFixed(2)}}x${{rect.height.toFixed(2)}}`); break;
            }}
          }}
          if (pair) {{
            const rect = pair.getBoundingClientRect();
            const orientation = pair.getAttribute('data-photo-orientation');
            const expectedHeight = orientation === 'landscape' ? 223 : null;
            if (!nearPx(rect.width, 710) || expectedHeight === null || !nearPx(rect.height, expectedHeight)) {{
              gateFail(`room pair geometry/orientation is invalid: ${{rect.width.toFixed(2)}}x${{rect.height.toFixed(2)}} ${{orientation}}`); break;
            }}
            const images = [...pair.children];
            if (images.length !== 2) {{ gateFail(`room pair requires exactly two direct images`); break; }}
            const left = images[0].getBoundingClientRect();
            const right = images[1].getBoundingClientRect();
            if (!nearPx(left.width, right.width) || !nearPx(right.left - left.right, 12) || !nearPx(left.height, rect.height) || !nearPx(right.height, rect.height)) {{
              gateFail(`room pair children must be equal-width, full-height, and 12px apart`); break;
            }}
          }}
          if (main && pair) {{
            const mainRect = main.getBoundingClientRect();
            const pairRect = pair.getBoundingClientRect();
            if (!nearPx(pairRect.top - mainRect.bottom, 12)) {{
              gateFail(`room main-to-pair gap must be 12px, got ${{(pairRect.top - mainRect.bottom).toFixed(2)}}px`); break;
            }}
          }}
        }}
      }}
    }} else if (assertion.type === 'rooms-long-meta-layout') {{
      if (!nodes.length && required) gateFail(`required selector ${{assertion.selector}} is missing`);
      const tolerance = Number(assertion.tolerance_px ?? 0.5);
      const minimumGap = Number(assertion.minimum_gap_px ?? 12);
      for (const header of nodes) {{
        const name = header.querySelector(':scope > .room__name');
        const meta = header.querySelector(':scope > .room__meta');
        if (!name || !meta) continue;
        const h = header.getBoundingClientRect();
        const n = name.getBoundingClientRect();
        const m = meta.getBoundingClientRect();
        const isSplit = meta.matches('.room__meta--split[data-room-meta-layout="long-parenthetical"]');
        const collides = n.right + minimumGap > m.left + tolerance;
        const overflows = m.scrollWidth > m.clientWidth + tolerance || m.right > h.right + tolerance || m.left < h.left - tolerance;
        const hasParenthetical = /\([^()]+\)/.test(meta.textContent || '');
        if (!isSplit) {{
          if (hasParenthetical && (collides || overflows)) {{
            gateFail('parenthetical room meta collides or overflows; use long-parenthetical layout');
            break;
          }}
          continue;
        }}
        const direct = Array.from(meta.children);
        const bed = direct[0];
        const divider = direct[1];
        const area = direct[2];
        if (direct.length !== 3 || !bed?.matches('.room__bed-stack') || !divider?.matches('.room__meta-divider') || !area?.matches('.room__area')) {{
          gateFail('long-parenthetical room meta must contain bed-stack, divider, and area in that order');
          break;
        }}
        const lines = Array.from(bed.children);
        const contentKind = meta.dataset.roomMetaContent || 'parenthetical';
        const alternativeBeds = contentKind === 'alternative-beds';
        if (!['parenthetical', 'alternative-beds'].includes(contentKind)) {{
          gateFail('unknown room meta content kind'); break;
        }}
        if (lines.length !== 2 || !(lines[0]?.textContent || '').trim() ||
            !(alternativeBeds ? /^或.+/.test((lines[1]?.textContent || '').trim()) : /^\([^()]+\)$/.test((lines[1]?.textContent || '').trim()))) {{
          gateFail(alternativeBeds ? 'alternative bed meta requires two nonempty lines, with 或 starting the second' : 'long-parenthetical room meta requires a complete parenthetical supplement on its second line');
          break;
        }}
        if (alternativeBeds) {{
          const compact = value => String(value || '').replace(/\s+/g, '');
          const sourceGroup = header.closest('[data-room-source-group]')?.getAttribute('data-room-source-group');
          const candidates = (cfg.content_contract.rooms || []).filter(room => sourceGroup
            ? room.source_group === sourceGroup : compact(room.name) === compact(name.textContent));
          const actual = compact(lines[0].textContent + lines[1].textContent + '｜' + area.textContent);
          if (candidates.length !== 1 || compact(candidates[0].meta) !== actual) {{
            gateFail('alternative bed lines and area must exactly match this room in the effective content contract'); break;
          }}
        }}
        const ms = getComputedStyle(meta);
        const bs = getComputedStyle(bed);
        const ds = getComputedStyle(divider);
        const dr = divider.getBoundingClientRect();
        if (ms.display !== 'grid' || bs.display !== 'flex' || bs.flexDirection !== 'column' || bs.alignItems !== 'flex-end' || bs.textAlign !== 'right') {{
          gateFail('long-parenthetical room meta must be a grid with a right-aligned vertical bed stack');
          break;
        }}
        if (Math.abs(dr.width - 1) > tolerance || Math.abs(dr.height - 52) > tolerance || ds.backgroundColor !== getComputedStyle(meta).color) {{
          gateFail(`long-parenthetical divider must be 1x52px and current text color, got ${{dr.width.toFixed(1)}}x${{dr.height.toFixed(1)}} ${{ds.backgroundColor}}`);
          break;
        }}
        if (collides || overflows) {{
          gateFail('long-parenthetical room meta still collides with room name or header bounds');
          break;
        }}
      }}
    }} else if (assertion.type === 'package-room-token-wrap') {{
      if (!nodes.length && required) gateFail(`required selector ${{assertion.selector}} is missing`);
      const tokenSelector = assertion.token_selector || '.room-token';
      for (const node of nodes) {{
        const tokens = [...node.querySelectorAll(`:scope > ${{tokenSelector}}`)];
        const directText = [...node.childNodes].filter(child => child.nodeType === Node.TEXT_NODE && (child.textContent || '').trim());
        const oriental = node.closest('[data-package-group]')?.getAttribute('data-package-style') === 'oriental';
        const cell = node.closest(oriental ? assertion.oriental_cell_selector : '.cell--room');
        if (!cell) {{ gateFail('Package room token cannot find its room cell'); continue; }}
        // The Oriental asset uses a plain paragraph for a single room name.
        // Multiple room names still require explicit, indivisible tokens.
        if (oriental && !tokens.length && !node.children.length && node.textContent.trim() && !/[/／、]/.test(node.textContent)) {{
          const range = document.createRange(); range.selectNodeContents(node);
          const rects = [...range.getClientRects()].filter(rect => rect.width > 0 && rect.height > 0);
          const bounds = cell.getBoundingClientRect();
          if (!rects.length || rects.some(rect => Math.abs(rect.top - rects[0].top) > 1 || rect.left < bounds.left - .5 || rect.right > bounds.right + .5))
            gateFail('Package room token plain Oriental name wraps or overflows its cell');
          continue;
        }}
        if (!tokens.length || directText.length) {{ gateFail('Package room token wrapper has unclassified direct text'); break; }}
        const cellRect = cell && cell.getBoundingClientRect();
        for (const token of tokens) {{
          const style = getComputedStyle(token);
          const rect = token.getBoundingClientRect();
          if (style.whiteSpace !== 'nowrap') {{ gateFail(`Package room token must be nowrap: ${{token.textContent.trim()}}`); break; }}
          const range = document.createRange(); range.selectNodeContents(token);
          const inkRects = [...range.getClientRects()];
          if (cellRect && [rect, ...inkRects].some(box => box.left < cellRect.left - .5 || box.right > cellRect.right + .5)) {{ gateFail(`Package room token overflows its cell: ${{token.textContent.trim()}}`); break; }}
        }}
      }}
    }} else if (assertion.type === 'package-multiline-breathing') {{
      if (!nodes.length && required) gateFail(`required selector ${{assertion.selector}} is missing`);
      const tokenSelector = assertion.token_selector || '.room-token';
      const minimum = Number(assertion.minimum_vertical_space_px ?? 12);
      for (const node of nodes) {{
        const tokens = [...node.querySelectorAll(`:scope > ${{tokenSelector}}`)];
        if (tokens.length < 2) continue;
        const rects = tokens.map(token => token.getBoundingClientRect());
        const lineTops = [];
        for (const rect of rects) if (!lineTops.some(top => Math.abs(top - rect.top) <= 1)) lineTops.push(rect.top);
        if (lineTops.length < 2) continue;
        const oriental = node.closest('[data-package-group]')?.getAttribute('data-package-style') === 'oriental';
        const cell = node.closest((oriental && assertion.oriental_cell_selector) || assertion.cell_selector || '.cell--room');
        if (!cell) {{ gateFail('Package multiline room breathing space cannot find its room cell'); break; }}
        const cellRect = cell.getBoundingClientRect();
        const inkTop = Math.min(...rects.map(rect => rect.top));
        const inkBottom = Math.max(...rects.map(rect => rect.bottom));
        const topSpace = inkTop - cellRect.top;
        const bottomSpace = cellRect.bottom - inkBottom;
        if (topSpace < minimum - .5 || bottomSpace < minimum - .5) {{
          gateFail(`Package multiline room breathing space requires ${{minimum}}px top/bottom, got ${{topSpace.toFixed(2)}}/${{bottomSpace.toFixed(2)}}px`);
          break;
        }}
      }}
    }} else if (assertion.type === 'package-price-semantics') {{
      if (!nodes.length && required) gateFail(`required selector ${{assertion.selector}} is missing`);
      for (const node of nodes) {{
        const text = (node.textContent || '').trim();
        const staySelector = assertion.roles?.stay || '.oriental-price__stay';
        const numberSelector = assertion.roles?.number || '.oriental-price__number';
        const unitSelector = assertion.roles?.unit || '.oriental-price__unit';
        const stay = node.querySelector(staySelector);
        const number = node.querySelector(numberSelector);
        const unit = node.querySelector(unitSelector);
        if (/\d+\s*晚/.test(text) && !stay) {{ gateFail('Package price night count must use the stay semantic role'); break; }}
        if (!number || !unit) {{ gateFail('Package price requires number and unit semantic roles'); break; }}
        for (const [selector, expected] of Object.entries(assertion.styles || {{}})) {{
          const target = node.querySelector(selector);
          if (!target) continue;
          const computed = getComputedStyle(target);
          for (const [property, value] of Object.entries(expected || {{}})) {{
            const actual = computed.getPropertyValue(property).trim();
            if (actual !== String(value)) {{ gateFail(`${{selector}} ${{property}} expected ${{value}} got ${{actual}}`); break; }}
          }}
        }}
      }}
    }} else if (assertion.type === 'closed-layout-atom') {{
      const token = String(assertion.plan_token || '');
      const moduleScope = assertion.selector.includes('data-zone1') ? 'zone1' : (assertion.selector.includes('data-zone2') ? 'zone2' : '');
      const active = (cfg.modules || []).some(module => (!moduleScope || String(module.id || '').startsWith(moduleScope)) && (module.required_selectors || []).some(selector => assertion.selector.includes(selector)));
      if (active && !nodes.length) gateFail(`selected closed layout ${{token || assertion.selector}} is missing`);
      for (const node of nodes) {{
        const direct = Array.from(node.children);
        const expectedChildren = assertion.direct_children || [];
        if (direct.length !== expectedChildren.length || expectedChildren.some((selector, index) => !direct[index]?.matches(selector))) {{
          gateFail(`closed layout direct children mismatch for ${{assertion.selector}}`); break;
        }}
        const roles = Array.from(node.querySelectorAll('[data-photo-role]')).map(el => el.dataset.photoRole);
        if (JSON.stringify(roles) !== JSON.stringify(assertion.photo_roles || [])) {{ gateFail(`closed layout photo roles mismatch: ${{roles.join(',')}}`); break; }}
        if (Number(assertion.cell_count || roles.length) !== roles.length) {{ gateFail('closed layout photo cell count mismatch'); break; }}
        if (!node.querySelector(assertion.embedded_body_selector || ':scope .pa-style5__body')) {{ gateFail('closed layout embedded body slot is missing'); break; }}
        const gap = parseFloat(getComputedStyle(node).gap);
        if (Number.isFinite(Number(assertion.image_gap_px)) && Math.abs(gap - Number(assertion.image_gap_px)) > 0.5) {{ gateFail(`closed layout image gap expected ${{assertion.image_gap_px}}px got ${{gap}}px`); break; }}
        if (assertion.adaptive_group_selector) {{
          const adaptive = node.querySelector(assertion.adaptive_group_selector);
          const minHeight = Number(assertion.adaptive_height_min_px);
          const maxHeight = Number(assertion.adaptive_height_max_px);
          if (!adaptive) {{ gateFail('closed layout adaptive group is missing'); break; }}
          const actualHeight = adaptive.getBoundingClientRect().height;
          if ((Number.isFinite(minHeight) && actualHeight < minHeight - 0.5) || (Number.isFinite(maxHeight) && actualHeight > maxHeight + 0.5)) {{
            const rangeLabel = Number.isFinite(maxHeight) ? `${{minHeight}}-${{maxHeight}}px` : `at least ${{minHeight}}px`;
            gateFail(`closed layout adaptive height must be ${{rangeLabel}}; got ${{actualHeight.toFixed(2)}}px`); break;
          }}
        }}
        if (assertion.adaptive_image_selector) {{
          const adaptiveImage = node.querySelector(assertion.adaptive_image_selector);
          const minImageHeight = Number(assertion.adaptive_image_min_height_px);
          if (!adaptiveImage) {{ gateFail('closed layout adaptive image is missing'); break; }}
          const actualImageHeight = adaptiveImage.getBoundingClientRect().height;
          if (Number.isFinite(minImageHeight) && actualImageHeight < minImageHeight - 0.5) {{
            gateFail(`closed layout adaptive image must remain at least ${{minImageHeight}}px high; got ${{actualImageHeight.toFixed(2)}}px`); break;
          }}
        }}
        if (Array.isArray(assertion.bottom_align_selectors) && assertion.bottom_align_selectors.length === 2) {{
          const firstBottomNode = node.querySelector(assertion.bottom_align_selectors[0]);
          const secondBottomNode = node.querySelector(assertion.bottom_align_selectors[1]);
          if (!firstBottomNode || !secondBottomNode) {{ gateFail('closed layout bottom-alignment nodes are missing'); break; }}
          const firstBottom = firstBottomNode.getBoundingClientRect().bottom;
          const secondBottom = secondBottomNode.getBoundingClientRect().bottom;
          if (Math.abs(firstBottom - secondBottom) > 0.5) {{
            gateFail(`closed layout image bottoms must align; delta ${{Math.abs(firstBottom - secondBottom).toFixed(2)}}px`); break;
          }}
        }}
        if (assertion.overflow_guard_selector) {{
          const guard = node.querySelector(assertion.overflow_guard_selector);
          if (!guard) {{ gateFail('closed layout overflow guard is missing'); break; }}
          if (guard.scrollHeight > guard.clientHeight + 1) {{
            gateFail('closed layout copy does not fit within the adaptive height cap; choose a copy-outside layout'); break;
          }}
        }}
      }}
    }} else if (!nodes.length) {{
      if (required) gateFail(`required selector ${{assertion.selector}} is missing`);
    }} else if (assertion.type === 'text-pattern') {{
      const pattern = new RegExp(assertion.pattern, assertion.flags || '');
      for (const node of nodes) {{
        const matched = pattern.test(node.textContent || '');
        pattern.lastIndex = 0;
        if ((assertion.mode === 'forbid' && matched) || (assertion.mode !== 'forbid' && !matched)) {{
          gateFail(`text rule failed for ${{assertion.selector}}`);
          break;
        }}
      }}
    }} else if (assertion.type === 'attribute') {{
      const pattern = assertion.pattern ? new RegExp(assertion.pattern, assertion.flags || '') : null;
      for (const node of nodes) {{
        const value = node.getAttribute(assertion.name);
        if ((assertion.value !== undefined && value !== assertion.value) || (pattern && !pattern.test(value || ''))) {{
          gateFail(`attribute ${{assertion.name}} failed for ${{assertion.selector}}`);
          break;
        }}
      }}
    }} else if (assertion.type === 'computed-style') {{
      for (const node of nodes) {{
        const computed = getComputedStyle(node, assertion.pseudo || null);
        for (const [property, expected] of Object.entries(assertion.styles || {{}})) {{
          const actual = computed.getPropertyValue(property).trim();
          let ok = true;
          if (typeof expected === 'number') ok = near(actual, expected);
          else if (typeof expected === 'string') ok = actual === expected;
          else if (expected && Array.isArray(expected.allowed)) ok = expected.allowed.includes(actual);
          else if (expected && expected.min !== undefined) ok = parseFloat(actual) >= expected.min && (expected.max === undefined || parseFloat(actual) <= expected.max);
          else if (expected && expected.equals !== undefined) ok = actual === String(expected.equals);
          if (!ok) {{ gateFail(`${{assertion.selector}} ${{property}} expected ${{JSON.stringify(expected)}} got ${{actual}}`); break; }}
        }}
      }}
    }}
    checks.push(`${{rule.skill}}/${{rule.id}} gate checked`);
  }}
  const visualRoles = inspectPosterVisualRoles(document.querySelector('.poster') || document.body, cfg.content_contract, cfg.preflight.confirmed_styles || []);
  errors.push(...visualRoles.errors); checks.push(...visualRoles.checks);
  const report = {{status: errors.length ? 'failed' : 'passed', checks, errors, oriental_coverage: orientalCoverage}};
  const pre = document.createElement('pre');
  pre.id = 'full-poster-render-report';
  pre.textContent = JSON.stringify(report);
  document.body.appendChild(pre);
}})();
</script>
"""


def validate(html_path: pathlib.Path, plan_path: pathlib.Path, contract_path: pathlib.Path, report_path: pathlib.Path | None) -> int:
    chrome = chrome_path()
    if not chrome:
        return diagnostic_failure(report_path, html_path, "environment", "chrome-discovery", "Chrome/Chromium is required for computed-style validation")
    source = html_path.read_text(encoding="utf-8")
    plan = load_json(plan_path)
    gate_rules, gate_errors = load_skill_render_rules(plan.get("skill_gate_contracts", []))
    if gate_errors:
        return diagnostic_failure(report_path, html_path, "configuration", "gate-contract", "; ".join(gate_errors))
    probe = build_probe(plan, load_json(contract_path), gate_rules)
    if "</body>" not in source.lower():
        return diagnostic_failure(report_path, html_path, "input", "probe-injection", "HTML is missing </body>; render probe cannot be injected")
    target = re.sub(r"</body>", lambda _: probe + "\n</body>", source, count=1, flags=re.IGNORECASE)
    temp_path = html_path.with_name(f".{html_path.stem}.render-validator.html")
    try:
        temp_path.write_text(target, encoding="utf-8")
    except OSError:
        handle = tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".render-validator.html",
            prefix=f"{html_path.stem}-",
            delete=False,
        )
        with handle:
            handle.write(target)
        temp_path = pathlib.Path(handle.name)
    chrome_profile = tempfile.TemporaryDirectory(prefix="poster-render-validator-")
    command = build_chrome_command(chrome, temp_path, pathlib.Path(chrome_profile.name))
    if os.environ.get("POSTER_RENDER_DRIVER") == "playwright":
        node = node_path()
        if node is None:
            temp_path.unlink(missing_ok=True)
            chrome_profile.cleanup()
            return diagnostic_failure(report_path, html_path, "environment", "node-discovery", "Node.js was not found; configure POSTER_NODE_PATH with an executable absolute path")
        command = [str(node), str(pathlib.Path(__file__).with_name("render_probe_driver.cjs")), str(chrome), str(temp_path.resolve())]
    try:
        try:
            # Chrome's macOS updater may inherit stdout/stderr and keep PIPE handles
            # open after the headless browser exits. File-backed capture lets us wait
            # for the browser process itself without falsely timing out on those
            # unrelated descendants.
            with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as stdout_file, \
                    tempfile.TemporaryFile(mode="w+", encoding="utf-8") as stderr_file:
                completed = subprocess.run(
                    command, text=True, stdout=stdout_file, stderr=stderr_file, timeout=180
                )
                stdout_file.seek(0)
                stderr_file.seek(0)
                result = subprocess.CompletedProcess(
                    command, completed.returncode, stdout_file.read(), stderr_file.read()
                )
        except subprocess.TimeoutExpired as exc:
            return diagnostic_failure(
                report_path, html_path, "environment", "chrome-execution",
                "Chrome render probe timed out after 180 seconds",
                command=command, stdout_tail=(exc.stdout or "")[-2000:], stderr_tail=(exc.stderr or "")[-2000:],
            )
        except OSError as exc:
            return diagnostic_failure(
                report_path, html_path, "environment", "chrome-execution",
                f"Chrome could not be executed: {exc}", command=command,
            )
    finally:
        temp_path.unlink(missing_ok=True)
        chrome_profile.cleanup()
    match = re.search(r'<pre id="full-poster-render-report">(.*?)</pre>', result.stdout, re.DOTALL | re.IGNORECASE)
    if not match:
        return diagnostic_failure(
            report_path, html_path, "environment", "probe-report",
            "Chrome completed without producing the embedded render report",
            chrome=str(chrome), returncode=result.returncode, command=command,
            stdout_tail=result.stdout[-3000:], stderr_tail=result.stderr[-3000:],
        )
    report = json.loads(html_module.unescape(match.group(1)))
    report.update({
        "failure_kind": "rule-violation" if report["status"] != "passed" else None,
        "stage": "computed-style-rules",
        "html": str(html_path),
        "validated_at_ns": time.time_ns(),
    })
    write_report(report_path, report)
    if report["status"] != "passed":
        for error in report["errors"]:
            print(f"[FAIL] {error['rule']}: {error['message']}", file=sys.stderr)
        return 2
    print(f"[ok] rendered full-poster contract passed: {html_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--html", required=True, type=pathlib.Path)
    parser.add_argument("--plan", required=True, type=pathlib.Path)
    parser.add_argument("--contract", required=True, type=pathlib.Path)
    parser.add_argument("--report", type=pathlib.Path)
    args = parser.parse_args()
    try:
        return validate(
            args.html.resolve(), args.plan.resolve(), args.contract.resolve(),
            args.report.resolve() if args.report else None,
        )
    except (OSError, ValueError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
        print(f"[FAIL] render validator input error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
