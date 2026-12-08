#!/usr/bin/env python3
"""
hotel-poster-tongdui validator.

Purpose:
  Check only tongdui-specific hard rules plus minimal full-poster invariants.
  Atomic visual correctness still belongs to poster-module-validator.py for
  package / zone1 / rooms / notice.

Run:
  python3 /__HOTEL_POSTER_SUITE__/agent/hooks/tongdui-validator.py /abs/path/index.html
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys


ARGV_MODE = len(sys.argv) > 1
HARNESS_MODE = os.environ.get("TONGDUI_HARNESS") == "1"
if ARGV_MODE:
    data = {"tool_name": "Write", "tool_input": {"file_path": sys.argv[1]}}
else:
    try:
        data = json.loads(sys.stdin.read())
    except Exception:
        sys.exit(0)

tool_name = data.get("tool_name", "")
if tool_name not in ("Write", "Edit"):
    sys.exit(0)

fp = (
    data.get("tool_input", {}).get("file_path")
    or data.get("tool_response", {}).get("filePath")
    or ""
)
if not fp.endswith(".html"):
    sys.exit(0)

# Trigger on English paths and Chinese output folder names.
if "tongdui" not in fp.lower() and "通兑" not in fp:
    sys.exit(0)

p = pathlib.Path(fp)
if not p.exists():
    sys.exit(0)

try:
    html = p.read_text(encoding="utf-8")
except Exception:
    sys.exit(0)

violations: list[str] = []
style_blocks = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.DOTALL | re.IGNORECASE))
body_text = re.sub(r"<style[^>]*>.*?</style>", "", html, flags=re.DOTALL | re.IGNORECASE)
body_text = re.sub(r"<!--.*?-->", "", body_text, flags=re.DOTALL)
plain_text = re.sub(r"<[^>]+>", "", body_text)


def has(pattern: str, source: str = html, flags: int = re.IGNORECASE | re.DOTALL) -> bool:
    return bool(re.search(pattern, source, flags))


def first_pos(patterns: list[str]) -> int | None:
    positions: list[int] = []
    for pattern in patterns:
        match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
        if match:
            positions.append(match.start())
    return min(positions) if positions else None


def nonempty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


# Semantic orchestration contract. HTML is not allowed to be the first place
# where property relationships, package scope, or module routing are decided.
manifest_path = p.parent / "tongdui-manifest.json"
manifest: dict = {}
if not manifest_path.exists():
    violations.append("❌ 缺 tongdui-manifest.json；必须先建立通兑内容模型，再渲染 HTML。")
else:
    try:
        loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            manifest = loaded
        else:
            violations.append("❌ tongdui-manifest.json 顶层必须是 object。")
    except Exception as exc:
        violations.append(f"❌ tongdui-manifest.json 无法解析：{exc}。")

if manifest:
    if manifest.get("version") != "1.1":
        violations.append("❌ 正式通兑交付的 manifest version 必须是 1.1；1.0 仅可作为旧项目只读资料。")

    if manifest.get("version") == "1.1":
        if not nonempty_string(manifest.get("asset_plan")):
            violations.append("❌ v1.1 manifest 缺 asset_plan。")
        for key in ("image_package", "content_contract"):
            value = manifest.get(key)
            if not nonempty_string(value) or not pathlib.Path(value).is_absolute():
                violations.append(f"❌ v1.1 manifest 缺绝对路径 {key}。")
        hero_prompt = manifest.get("hero_prompt")
        if not isinstance(hero_prompt, dict) or not all(nonempty_string(hero_prompt.get(k)) for k in ("prompt", "contract", "report")):
            violations.append("❌ v1.1 manifest 必须记录 hero_prompt.prompt/contract/report。")

    source = manifest.get("source")
    if not isinstance(source, dict) or not nonempty_string(source.get("wireframe")):
        violations.append("❌ tongdui manifest 缺 source.wireframe。")

    package_model = manifest.get("package")
    if not isinstance(package_model, dict):
        violations.append("❌ tongdui manifest 缺 package 内容模型。")
    else:
        if package_model.get("omit_stay_benefits") is not True:
            violations.append("❌ manifest.package.omit_stay_benefits 必须为 true。")
        if not nonempty_string(package_model.get("layout")) or not nonempty_string(package_model.get("asset")):
            violations.append("❌ manifest package 必须记录 layout 和具体 asset。")
        skus = package_model.get("skus")
        if not isinstance(skus, list) or not skus:
            violations.append("❌ manifest package 至少需要一个 SKU。")
        else:
            for index, sku in enumerate(skus, 1):
                if not isinstance(sku, dict) or not nonempty_string(sku.get("id")):
                    violations.append(f"❌ manifest package SKU {index} 缺 id。")
                    continue
                if not isinstance(sku.get("price_tiers"), list) or not sku.get("price_tiers"):
                    violations.append(f"❌ manifest package SKU `{sku.get('id')}` 缺 price_tiers。")
                if not isinstance(sku.get("inventory_refs"), list) or not sku.get("inventory_refs"):
                    violations.append(f"❌ manifest package SKU `{sku.get('id')}` 缺 inventory_refs。")

    groups = manifest.get("exchange_groups")
    group_ids: list[str] = []
    property_ids: list[str] = []
    if not isinstance(groups, list) or not groups:
        violations.append("❌ manifest.exchange_groups 必须是非空数组。")
        groups = []
    for index, group in enumerate(groups, 1):
        if not isinstance(group, dict):
            violations.append(f"❌ exchange group {index} 必须是 object。")
            continue
        group_id = group.get("id")
        group_type = group.get("type")
        if not nonempty_string(group_id):
            violations.append(f"❌ exchange group {index} 缺 id。")
            continue
        group_ids.append(group_id)
        if group_type not in {"independent", "joint-resort", "destination"}:
            violations.append(f"❌ group `{group_id}` type 必须是 independent/joint-resort/destination。")
        properties = group.get("properties")
        if not isinstance(properties, list) or not properties:
            violations.append(f"❌ group `{group_id}` 缺 properties。")
            properties = []
        if group_type == "independent" and len(properties) != 1:
            violations.append(f"❌ independent group `{group_id}` 必须且只能包含一家门店。")
        if group_type == "joint-resort" and len(properties) < 2:
            violations.append(f"❌ joint-resort group `{group_id}` 至少需要两家门店。")
        evidence = group.get("evidence")
        if not isinstance(evidence, dict) or evidence.get("source") not in {"user", "pdf", "wireframe"} or not nonempty_string(evidence.get("text")):
            violations.append(f"❌ group `{group_id}` 缺 user/pdf/wireframe 明确关系证据。")
        for prop in properties:
            if not isinstance(prop, dict) or not nonempty_string(prop.get("id")) or not nonempty_string(prop.get("name")):
                violations.append(f"❌ group `{group_id}` 的 property 缺 id/name。")
                continue
            property_ids.append(prop["id"])
            if prop["name"] not in plain_text:
                violations.append(f"❌ manifest 门店 `{prop['name']}` 未在 HTML 中出现。")
        expected_ids = [prop.get("id") for prop in properties if isinstance(prop, dict) and nonempty_string(prop.get("id"))]
        rooms_order = group.get("rooms_order")
        if not isinstance(rooms_order, list) or sorted(rooms_order) != sorted(expected_ids):
            violations.append(f"❌ group `{group_id}` 的 rooms_order 必须完整且仅包含本组 property ids。")
        group_zone1_ids = [
            item.get("section_id") for item in manifest.get("zone1_sections", [])
            if isinstance(item, dict) and item.get("exchange_group") == group_id
        ]
        zone1_order = group.get("zone1_order")
        if not isinstance(zone1_order, list) or zone1_order != group_zone1_ids:
            violations.append(f"❌ group `{group_id}` 的 zone1_order 必须与 manifest.zone1_sections 中本组 section 顺序一致。")

    if len(group_ids) != len(set(group_ids)):
        violations.append("❌ manifest exchange group id 重复。")
    if len(property_ids) != len(set(property_ids)):
        violations.append("❌ 同一家门店被放进多个 exchange group。")

    render_order = manifest.get("render_order")
    hero_token = "hero-placeholder" if manifest.get("hero_mode") == "prompt-only-placeholder" else "hero"
    expected_render_order = [hero_token, "package", *[f"group:{group_id}" for group_id in group_ids], "notice"]
    if render_order != expected_render_order:
        violations.append(f"❌ manifest.render_order 必须是 {expected_render_order}。")

    html_group_ids = re.findall(r'data-exchange-group=["\']([^"\']+)["\']', html, re.IGNORECASE)
    if html_group_ids != group_ids:
        violations.append(f"❌ HTML data-exchange-group 顺序 {html_group_ids} 与 manifest {group_ids} 不一致。")

    routes = manifest.get("module_routes")
    required_route_modules = {"package", "rooms", "notice"}
    routed_modules: set[str] = set()
    if not isinstance(routes, list):
        violations.append("❌ manifest.module_routes 必须是数组。")
        routes = []
    for route in routes:
        if not isinstance(route, dict):
            continue
        module = route.get("module")
        if nonempty_string(module):
            routed_modules.add(module)
        for key in ("module", "skill", "asset", "reason", "validator"):
            if not nonempty_string(route.get(key)):
                violations.append(f"❌ module route `{module or 'unknown'}` 缺 {key}。")
        asset = route.get("asset")
        if nonempty_string(asset):
            asset_path = pathlib.Path(asset)
            if asset_path.is_absolute() and not asset_path.exists():
                violations.append(f"❌ module route asset 不存在：{asset}。")
            if asset_path.name and asset_path.name not in html:
                violations.append(f"❌ module route asset `{asset_path.name}` 未写入 HTML 的 ASSET-SOURCE。")
    has_zone1_route = any(module == "zone1" or module.startswith("zone1-") for module in routed_modules)
    if not has_zone1_route:
        required_route_modules.add("zone1")
    if manifest.get("hero_mode") != "prompt-only-placeholder":
        required_route_modules.add("hero")
    missing_routes = sorted(required_route_modules - routed_modules)
    if missing_routes:
        violations.append(f"❌ manifest 缺 module routes：{missing_routes}。")

    visual_qa = manifest.get("visual_qa")
    if not isinstance(visual_qa, dict) or visual_qa.get("status") != "passed":
        violations.append("❌ visual_qa.status 必须为 passed；只跑代码 validator 不算完成。")
    else:
        preview_path = visual_qa.get("preview_path")
        preview_file = pathlib.Path(preview_path) if nonempty_string(preview_path) else None
        if preview_file is None or not preview_file.exists():
            violations.append("❌ visual_qa.preview_path 缺失或文件不存在。")
        elif preview_file.stat().st_mtime < p.stat().st_mtime:
            violations.append("❌ visual_qa.preview_path 比 HTML 旧；必须基于当前 HTML 重新渲染视觉 QA。")
        required_checks = {"overflow", "module-spacing", "image-crop", "text-wrap"}
        if manifest.get("hero_mode") != "prompt-only-placeholder":
            required_checks.add("topbar")
        checks = visual_qa.get("checks")
        if not isinstance(checks, list) or not required_checks.issubset(set(checks)):
            violations.append(f"❌ visual_qa.checks 必须包含 {sorted(required_checks)}。")

    validation = manifest.get("validation")
    if not isinstance(validation, dict):
        violations.append("❌ manifest.validation 必须存在。")
    elif HARNESS_MODE:
        if validation.get("status") not in {"pending", "running", "passed", "failed"}:
            violations.append("❌ harness 模式下 manifest.validation.status 必须是 pending/running/passed/failed。")
    elif validation.get("status") != "passed":
        violations.append("❌ 单独运行 validator 时 manifest.validation.status 必须为 passed；正式交付以 harness report 为准。")


# Minimal full-poster invariants. poster-validator intentionally skips tongdui.
if not has(r"(?:width|--poster-w)\s*:\s*790px"):
    violations.append("❌ 海报宽度必须是 790px。")

poster_rule = re.search(r"\.poster\s*\{[^}]*\}", style_blocks, re.IGNORECASE | re.DOTALL)
if poster_rule and "overflow:hidden" not in poster_rule.group(0).replace(" ", ""):
    violations.append("❌ .poster 缺 overflow:hidden，通兑也要继承 full-poster 防溢出规则。")

if has(r"#000(?![0-9a-fA-F])|#000000"):
    violations.append("❌ 不要使用 #000/#000000 纯黑，继承 full-poster 图包气质色规则。")

oriental_theme = has(r'<main\b[^>]*class="[^"]*\bposter\b[^"]*"[^>]*data-style-variant="oriental"', html)
if not oriental_theme and has(r"Songti\s+SC|STSong", style_blocks):
    violations.append("❌ 通兑标题字体不要使用 Songti SC/STSong；通兑海报标题体系必须使用 Fliggy fonts。")

if has(r'class="[^"]*\bhotel-name\b[^"]*"'):
    hotel_name_rule = re.search(r"\.hotel-name\s*\{([^}]*)\}", style_blocks, re.IGNORECASE | re.DOTALL)
    if not hotel_name_rule or not re.search(r"(?:font\s*:[^;]*|font-size\s*:\s*)48px", hotel_name_rule.group(1), re.IGNORECASE):
        violations.append("❌ 通兑独立酒店名 `.hotel-name` 必须使用48px，比通用模块标题高一档。")
    if hotel_name_rule and not re.search(r"(?:font\s*:\s*900|font-weight\s*:\s*900)", hotel_name_rule.group(1), re.IGNORECASE):
        violations.append("❌ 通兑独立酒店名 `.hotel-name` 必须使用 Fliggy Black 900。")

if has(r"平方米|平米|㎡", plain_text):
    violations.append("❌ 房型面积必须统一为英文 m²，不要保留 平方米/平米/㎡。")

if has(r'class="[^"]*(?:^|\s)hero(?:\s|$)[^"]*"') and not has(r'class="[^"]*\b(?:hero__top|hero__topbar)\b[^"]*"'):
    violations.append("❌ Hero 成图接入后必须叠加 topbar；若用户要 logo-only，也要保留 hero__top/hero__topbar 结构。")
if has(r'class="[^"]*\bhero\b[^"]*"') and has(r'class="[^"]*\b(?:hero__top|hero__topbar)\b[^"]*"') and not has(r"hero-topbar-pig-logo|xiaozhu-logo|assets/img/logo\.png|alt=[\"']小猪民宿[\"']"):
    violations.append("❌ 通兑 Hero topbar 必须使用白色小猪民宿 logo；不能用酒店字标或自造文字 logo。")
if has(r'class="[^"]*\bhero__addr\b[^"]*"'):
    addr_rules = re.findall(r"\.hero__addr\s*\{([^}]*)\}", style_blocks, re.IGNORECASE | re.DOTALL)
    addr_css = addr_rules[-1] if addr_rules else ""
    font_ok = bool(
        re.search(r"font\s*:\s*400\s+28px/1[^;]*PingFang SC", addr_css, re.IGNORECASE)
        or (
            re.search(r"font-size\s*:\s*28px", addr_css, re.IGNORECASE)
            and re.search(r"font-weight\s*:\s*(?:400|normal)", addr_css, re.IGNORECASE)
            and re.search(r"line-height\s*:\s*1(?:\.0+)?(?:\s*;|\s*$)", addr_css, re.IGNORECASE)
            and re.search(r"font-family\s*:[^;]*PingFang SC", addr_css, re.IGNORECASE)
        )
    )
    color_ok = bool(re.search(r"color\s*:\s*#(?:fff|ffffff)(?:\s*;|\s*$)", addr_css, re.IGNORECASE))
    opacity_ok = bool(re.search(r"opacity\s*:\s*1(?:\.0+)?(?:\s*;|\s*$)", addr_css, re.IGNORECASE))
    shadow_ok = bool(re.search(r"text-shadow\s*:\s*none(?:\s*;|\s*$)", addr_css, re.IGNORECASE))
    filter_ok = bool(re.search(r"filter\s*:\s*none(?:\s*;|\s*$)", addr_css, re.IGNORECASE))
    if not all((font_ok, color_ok, opacity_ok, shadow_ok, filter_ok)):
        violations.append("❌ `.hero__addr` 必须为 PingFang SC Regular 28px/1、#fff、opacity:1、text-shadow:none、filter:none；地址颜色不得透明。")

if has(r'<header[^>]*class="[^"]*\bsection-title\b[^"]*"[^>]*>\s*<div[^>]*class="[^"]*\bsection-title__en\b[^"]*"[\s\S]*?<h2', html):
    violations.append("❌ 模块 section title 顺序错误：必须中文 h2 在上，EN 副标在下。")


# Module order: Hero -> Package -> exchange groups/zone1+rooms -> Notice.
positions = {
    "hero": first_pos([r'class="[^"]*\bhero\b[^"]*"']),
    "package": first_pos([
        r'class="[^"]*\b(?:package-section|pkg-section)\b[^"]*"',
        r"套餐详情",
        r'class="[^"]*\bpkg-card\b[^"]*"',
    ]),
    "zone1": first_pos([
        r'class="[^"]*\b(?:public-section|gongqu-section|z1-sec|zone1)\b[^"]*"',
        r"门店介绍|酒店介绍|公区介绍",
    ]),
    "rooms": first_pos([
        r'class="[^"]*\brooms-section\b[^"]*"',
        r"房型介绍",
        r'class="[^"]*\broom\b[^"]*"',
    ]),
    "notice": first_pos([
        r'class="[^"]*\bnotice-section\b[^"]*"',
        r"购买须知",
        r'class="[^"]*\bnotice-card\b[^"]*"',
    ]),
}

for name in ("hero", "package", "zone1", "rooms", "notice"):
    if positions[name] is None:
        violations.append(f"❌ 缺少 {name} 模块。通兑仍应是 Hero → Package → exchange groups → Notice。")

if all(positions[name] is not None for name in positions):
    if not (positions["hero"] < positions["package"] < positions["zone1"] <= positions["rooms"] < positions["notice"]):
        violations.append("❌ 模块顺序错误：应为 Hero → Package → zone1/rooms exchange groups → Notice。")


# Asset-source contract. Tongdui must not hand-roll modules.
required_sources = {
    "package": r"ASSET-SOURCE:\s*(?:[^\n|]*?/\.agents/skills/)?hotel-poster-package/assets/",
    "zone1": r"ASSET-SOURCE:\s*(?:[^\n|]*?/\.agents/skills/)?hotel-poster-zone1-narrative/assets/",
    "rooms": r"ASSET-SOURCE:\s*(?:[^\n|]*?/\.agents/skills/)?hotel-poster-rooms",
    "notice": r"ASSET-SOURCE:\s*(?:[^\n|]*?/\.agents/skills/)?hotel-poster-notice/(?:assets/|SKILL)",
}
for name, pattern in required_sources.items():
    if not has(pattern):
        violations.append(f"❌ {name} 缺具体 ASSET-SOURCE。通兑必须继承 atomic module asset，不能手写近似结构。")

if not has(r"DECISION:\s*package"):
    violations.append("❌ 缺 package DECISION。需要说明 price/room 绑定和选型理由。")
if not has(r"DECISION:\s*(?:zone1|gongqu|公区)"):
    violations.append("❌ 缺 zone1 DECISION。需要说明按图数/方向选择了哪个 zone1 asset。")


# Joint group must be evidence-based, not inferred from same brand/place.
if has(r'class="[^"]*\bjoint-heading\b[^"]*"'):
    if not has(r"MERGE-EVIDENCE:\s*(?:user|PDF|pdf|线框|用户)"):
        violations.append("❌ 使用 joint-heading 时必须写 MERGE-EVIDENCE，证明用户/PDF 明确说这些店同属同一度假区。")
    if has(r"MERGE-EVIDENCE:[^-]*(?:same brand|same place|同品牌|同地名|同湖区|地址接近|推断)"):
        violations.append("❌ joint-heading 的合并证据不能是同品牌/同地名/同湖区/地址接近。证据不足要拆独立门店组。")

if has(r'class="[^"]*\broom-group-title\b[^"]*"') and not has(r'class="[^"]*\bjoint-heading\b[^"]*"|MERGE-EVIDENCE:\s*(?:user|PDF|pdf|线框|用户)'):
    violations.append("❌ 独立门店组的“房型介绍”下不要再加酒店名子标题；只有同度假区联合组同时展示多店房型时才加。")


# Package-specific tongdui rules.
benefit_blocks = "\n".join(
    re.findall(
        r"<(?:div|section|article)[^>]*class=\"[^\"]*(?:benefit|pkg-benefits|shared-benefit)[^\"]*\"[^>]*>[\s\S]*?</(?:div|section|article)>",
        html,
        re.IGNORECASE,
    )
)
if re.search(r"【住】|\[住\]|入住权益|住宿权益|住：", benefit_blocks):
    violations.append("❌ Package 权益区不要展示住/入住权益；住宿信息已在房型/价格和 rooms block 表达。")

if has(r'class="[^"]*\bstore-benefit-card\b[^"]*"') and has(r'class="[^"]*\bstore-price\b[^"]*"') and has(r'class="[^"]*\bbenefit-panel\b[^"]*"'):
    violations.append("❌ K 门店权益双列不应同时承载门店、房型、价格和右侧权益；信息过密时改用同一个 H/J/L/N asset 的完整价房+权益+规则结构。")

package_model = manifest.get("package", {}) if isinstance(manifest, dict) else {}
declared_package_asset = pathlib.Path(package_model.get("asset", "")).name if isinstance(package_model, dict) else ""
package_sources = re.findall(
    r"ASSET-SOURCE:\s*(?:[^\n|]*?/\.agents/skills/)?hotel-poster-package/assets/(?:[^\s|/]+/)*([^\s|/]+\.html)",
    html,
    re.IGNORECASE,
)
if has(r"package-shared-benefits-rules\.html|shared-benefits-rules\.html"):
    violations.append("❌ 禁止 standalone/shared-benefits asset；通兑 Package 的价格、权益、规则必须来自同一个 package asset。")
if declared_package_asset:
    foreign_sources = sorted({name for name in package_sources if name != declared_package_asset})
    if foreign_sources:
        violations.append(f"❌ Package ASSET-SOURCE 与 manifest.package.asset 不同源：{foreign_sources}；必须统一为 {declared_package_asset}。")
    if (has(r"可使用日期|不可使用日期|加价规则") or benefit_blocks.strip()) and declared_package_asset not in package_sources:
        violations.append("❌ Package 权益/规则缺同源 ASSET-SOURCE；必须使用 manifest.package.asset 自带 layout。")

if has(r"class=\"[^\"]*pkg-card__room-col[^\"]*\"") and not has(r"class=\"[^\"]*pkg-card__price-col[^\"]*\""):
    violations.append("❌ Package 房型列存在但缺价格列；房型和价格必须同 row 绑定。")


# Zone1 mixed orientation guard. Static heuristic: if overlap is used, it must cite the overlap asset.
if has(r"class=\"[^\"]*(?:overlap|z1__overlap)[^\"]*\"") and not has(r"ASSET-SOURCE:\s*(?:[^\n|]*?/\.agents/skills/)?hotel-poster-zone1-narrative/assets/zone1-overlap-section.html"):
    violations.append("❌ 使用 overlap zone1 时必须引用新版 zone1-overlap-section asset。")


if not violations:
    sys.exit(0)

msg_lines = [
    f"⚠️⚠️⚠️ tongdui validator 发现 {len(violations)} 处违规 (file: {fp}):",
    "",
    *violations,
    "",
    "请修复通兑编排/asset 继承问题；模块内部视觉再跑 poster-module-validator。",
]

if ARGV_MODE:
    print("\n".join(msg_lines))
    sys.exit(1)
else:
    payload = {
        "systemMessage": f"⚠️ {len(violations)} 处通兑规则违规",
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": "\n".join(msg_lines),
        },
    }
    print(json.dumps(payload, ensure_ascii=False))
