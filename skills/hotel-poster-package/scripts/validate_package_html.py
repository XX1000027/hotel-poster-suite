#!/usr/bin/env python3
"""
Codex-side package validator.

This is the manual-hook equivalent for `hotel-poster-package`: after generating
or editing a package HTML demo/asset, run this script to catch common hard-rule
violations before delivery.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from html.parser import HTMLParser
import importlib.util
_identity_spec = importlib.util.spec_from_file_location("package_layout_identity", pathlib.Path(__file__).with_name("package_layout_identity.py"))
_identity_module = importlib.util.module_from_spec(_identity_spec)
_identity_spec.loader.exec_module(_identity_module)
has_layout_a = _identity_module.has_layout_a
_copy_spec = importlib.util.spec_from_file_location("package_copy_checks", pathlib.Path(__file__).with_name("package_copy_checks.py"))
_copy_module = importlib.util.module_from_spec(_copy_spec)
_copy_spec.loader.exec_module(_copy_module)
package_copy_errors = _copy_module.package_copy_errors
_scope_spec=importlib.util.spec_from_file_location("package_benefit_scope",pathlib.Path(__file__).with_name("package_benefit_scope.py"))
_scope_module=importlib.util.module_from_spec(_scope_spec);_scope_spec.loader.exec_module(_scope_module)


PRICE_REVERSED_PATTERNS = [
    re.compile(r"\d+\s*元起\s*\d+\s*晚"),
    re.compile(r"\d+\s*元起\s*\d+\s*天\s*\d+\s*晚"),
    re.compile(r"\d+\s*元起\s*[一二三四五六七八九十]+\s*晚"),
]

PRICE_LIANZHU_PATTERNS = [
    re.compile(r"\d+\s*晚\s*连住"),
    re.compile(r"元起\s*\d+\s*晚\s*连住"),
    re.compile(r"\d+\s*元起\s*\d+\s*晚\s*连住"),
]

RULE_BULLET_PATTERN = re.compile(
    r"[●•]\s*(有效使用日期|使用日期|加价政策|使用政策|退改规则|入住规则)"
)

CJK_SPACE_PATTERNS = [
    (re.compile(r"[一-鿿] +\d"), "CJK 空格 digit"),
    (re.compile(r"\d +[一-鿿]"), "digit 空格 CJK"),
    (re.compile(r"[一-鿿] +[A-Za-z]"), "CJK 空格 Latin"),
    (re.compile(r"[A-Za-z] +[一-鿿]"), "Latin 空格 CJK"),
    (re.compile(r"[一-鿿0-9] +[｜]"), "CJK/digit 空格 ｜"),
    (re.compile(r"[｜] +[一-鿿0-9]"), "｜ 空格 CJK/digit"),
]

MIDDLEDOT_PATTERN = re.compile(r"[一-鿿A-Za-z][ \t]+·|·[ \t]+[一-鿿A-Za-z]")

PACKAGE_ALLOWED_SPACING_PATTERNS = [
    re.compile(r"\d{4}/\d{1,2}/\d{1,2}\s*-\s*(?:\d{4}/)?\d{1,2}/\d{1,2}"),
    re.compile(r"(?:暑期|春节|元旦|清明|五一|端午|中秋|国庆)?\s*\d+\s*晚\s+\d+\s*店(?:通用|通兑)"),
    re.compile(r"(?:在线)?(?:补差|加价)\s*\d+\s*元(?:/[一-鿿A-Za-z]+)?"),
    re.compile(r"\d+\s*元(?:/[一-鿿A-Za-z]+)"),
]

ORIENTAL_HEADER_PATH = "M14 12C14 5.3726 19.3726 0 26 0H680C687.732 0 694 6.268 694 14C702.837 14 710 21.1634 710 30V74H0V26C0 18.268 6.268 12 14 12Z"
ORIENTAL_PACKAGE_STYLE_RE = re.compile(r"data-package-style\s*=\s*([\"'])oriental\1", re.IGNORECASE)

PACKAGE_ROLES = {"price-room", "benefits", "rules"}
PACKAGE_CONTENT_STATES = {"present", "explicit-none"}
BENEFIT_TAG_CLASSES = {
    "benefit__tag",
    "benefit-tag",
    "shared-benefit__tag",
    "oriental-benefit__tag",
    "pkg-benefit-group__tag",
    "pkg-dense-benefit__tag",
}
BENEFIT_CATEGORY_ALIASES = {"游", "娱", "礼", "赠", "玩", "行"}


class PackageSemanticParser(HTMLParser):
    """Collect final-output package groups and fail closed on misplaced roles."""

    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.group_stack: list[tuple[str, int]] = []
        self.groups: dict[str, dict[str, object]] = {}
        self.duplicate_groups: set[str] = set()
        self.roles_outside_groups: list[str] = []
        self.unknown_roles: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        group = values.get("data-package-group")
        if group:
            if group in self.groups:
                self.duplicate_groups.add(group)
            self.groups.setdefault(group, {
                "roles": [],
                "benefits_state": values.get("data-benefits-state"),
                "rules_state": values.get("data-rules-state"),
            })
            self.group_stack.append((group, self.depth))
        role = values.get("data-package-role")
        if role:
            if role not in PACKAGE_ROLES:
                self.unknown_roles.append(role)
            if not self.group_stack:
                self.roles_outside_groups.append(role)
            else:
                self.groups[self.group_stack[-1][0]]["roles"].append(role)
        if tag.lower() not in self.VOID:
            self.depth += 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag.lower() not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self.VOID:
            return
        self.depth -= 1
        while self.group_stack and self.group_stack[-1][1] == self.depth:
            self.group_stack.pop()


class BenefitTagParser(HTMLParser):
    """Collect visible category labels across every registered Package tag class."""

    VOID = PackageSemanticParser.VOID
    SCOPE_CARRIER_CLASSES = {"benefits", "oriental-benefits", "pkg-benefits", "pkg-benefits-cell"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.active: list[dict[str, object]] = []
        self.tags: list[tuple[str, str, str]] = []
        self.scope_stack: list[tuple[str, int]] = []
        self.benefits_stack: list[tuple[str, int]] = []
        self.benefits_serial = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        classes = set((values.get("class") or "").split())
        explicit_scope = (
            values.get("data-package-scope")
            or values.get("data-benefit-binding-id")
            or values.get("data-price-refs")
        )
        if explicit_scope:
            self.scope_stack.append((str(explicit_scope), self.depth))
        if values.get("data-package-role") == "benefits" or classes & self.SCOPE_CARRIER_CLASSES:
            self.benefits_serial += 1
            self.benefits_stack.append((f"benefits-{self.benefits_serial}", self.depth))
        if classes & BENEFIT_TAG_CLASSES:
            self.active.append({
                "depth": self.depth,
                "text": [],
                "source": values.get("data-benefit-source-tag") or "",
                "scope": self.scope_stack[-1][0] if self.scope_stack else (
                    self.benefits_stack[-1][0] if self.benefits_stack else "document"
                ),
            })
        if tag.lower() not in self.VOID:
            self.depth += 1

    def handle_data(self, data: str) -> None:
        for item in self.active:
            item["text"].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self.VOID:
            return
        self.depth -= 1
        while self.active and self.active[-1]["depth"] == self.depth:
            item = self.active.pop()
            self.tags.append(("".join(item["text"]), str(item["source"]), str(item["scope"])))
        while self.scope_stack and self.scope_stack[-1][1] == self.depth:
            self.scope_stack.pop()
        while self.benefits_stack and self.benefits_stack[-1][1] == self.depth:
            self.benefits_stack.pop()


class SharedRuleParser(HTMLParser):
    """Collect visible keys from each shared rule row."""

    VOID = PackageSemanticParser.VOID

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.rows: list[dict[str, object]] = []
        self.active_rows: list[dict[str, object]] = []
        self.active_keys: list[dict[str, object]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        classes = set((dict(attrs).get("class") or "").split())
        if "shared-rule" in classes:
            row = {"depth": self.depth, "key": [], "has_key": False}
            self.active_rows.append(row)
        if "shared-rule__key" in classes and self.active_rows:
            self.active_rows[-1]["has_key"] = True
            self.active_keys.append({"depth": self.depth, "row": self.active_rows[-1]})
        if tag.lower() not in self.VOID:
            self.depth += 1

    def handle_data(self, data: str) -> None:
        for active in self.active_keys:
            active["row"]["key"].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self.VOID:
            return
        self.depth -= 1
        while self.active_keys and self.active_keys[-1]["depth"] == self.depth:
            self.active_keys.pop()
        while self.active_rows and self.active_rows[-1]["depth"] == self.depth:
            self.rows.append(self.active_rows.pop())


def normalize_benefit_tag_text(value: str) -> str:
    return re.sub(r"[\s\[\]【】()（）「」:：]", "", value)


def validate_benefit_category_normalization(html: str) -> list[str]:
    """Visible benefit categories use canonical groups; source copy stays in items."""
    parser = BenefitTagParser()
    parser.feed(html)
    violations: list[str] = []

    violations.extend(package_copy_errors(html))
    seen: set[tuple[str, str]] = set()
    for raw_text, raw_source, scope in parser.tags:
        visible = normalize_benefit_tag_text(raw_text)
        if visible in BENEFIT_CATEGORY_ALIASES:
            violations.append(
                f"❌ 权益类别 `{visible}` 必须归并到 `享`，不能作为独立可见类别；"
                "将项目原文并入同一作用范围的享类 carrier。"
            )
        canonical_key = (scope, visible)
        if visible in {"住", "食", "享"} and canonical_key in seen:
            violations.append(
                f"❌ 同一权益作用范围 `{scope}` 内出现了重复的 `{visible}` carrier；"
                "同类别项目必须汇总到一个类别 carrier。"
            )
        seen.add(canonical_key)
        source_parts = {
            normalize_benefit_tag_text(part)
            for part in re.split(r"[,，/、]", raw_source)
            if normalize_benefit_tag_text(part)
        }
        if source_parts & BENEFIT_CATEGORY_ALIASES and visible != "享":
            violations.append(
                f"❌ 来源类别 {sorted(source_parts)} 已记录，但可见类别是 `{visible}`；"
                "游/娱/礼/赠/玩/行必须统一显示为享。"
            )
    return violations


def validate_final_package_semantics(html: str) -> list[str]:
    """Require stable semantic interfaces on a composed full-poster Package."""
    if not re.search(r'class=["\'][^"\']*\bpackage-section\b', html, re.IGNORECASE):
        return []
    errors: list[str] = []
    parser = PackageSemanticParser()
    parser.feed(html)
    if not parser.groups:
        return ["❌ 完整海报 Package 缺少 data-package-group 根节点；validator 无法锁定套餐 family。"]
    if parser.duplicate_groups:
        errors.append(f"❌ data-package-group 必须唯一，发现重复：{sorted(parser.duplicate_groups)}。")
    if parser.roles_outside_groups:
        errors.append(f"❌ data-package-role 必须位于对应 data-package-group 内，发现游离 role：{parser.roles_outside_groups}。")
    if parser.unknown_roles:
        errors.append(f"❌ Package 使用了未知 data-package-role：{sorted(set(parser.unknown_roles))}。")
    for group, payload in parser.groups.items():
        roles = set(payload["roles"])
        states = {
            "benefits": payload.get("benefits_state"),
            "rules": payload.get("rules_state"),
        }
        for role, state in states.items():
            if state not in PACKAGE_CONTENT_STATES:
                errors.append(
                    f"❌ Package group {group!r} 的 {role} 状态必须明确为 present 或 explicit-none；"
                    "缺失/未知状态视为 unresolved。"
                )
        required = {"price-room"} | {role for role, state in states.items() if state == "present"}
        missing = required - roles
        if missing:
            errors.append(f"❌ Package group {group!r} 缺少当前状态要求的语义 role：{sorted(missing)}。")
    return errors


def read_html(path: pathlib.Path) -> str:
    html = path.read_text(encoding="utf-8")
    linked_css: list[str] = []
    for href in re.findall(r'<link[^>]+rel=["\']stylesheet["\'][^>]+href=["\']([^"\']+)["\']', html, re.IGNORECASE):
        if re.search(r"^[a-z]+://", href, re.IGNORECASE):
            continue
        css_path = (path.parent / href).resolve()
        if css_path.is_file():
            linked_css.append(css_path.read_text(encoding="utf-8"))
    return html + ("\n<style data-validator-linked-css>\n" + "\n".join(linked_css) + "\n</style>" if linked_css else "")


def extract_style_blocks(html: str) -> str:
    return "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.DOTALL | re.IGNORECASE))


def css_rule(css: str, selector: str) -> str:
    match = re.search(rf"{re.escape(selector)}\s*\{{([^}}]*)\}}", css, re.DOTALL | re.IGNORECASE)
    return match.group(1) if match else ""


def css_exact_rule(css: str, selector: str) -> str:
    found = ""
    normalized = re.sub(r"\s+", " ", selector.strip())
    for match in re.finditer(r"^\s*([^{}]+)\{([^{}]*)\}", css, re.MULTILINE):
        selectors = [re.sub(r"\s+", " ", item.strip()) for item in match.group(1).split(",")]
        if normalized in selectors:
            found = match.group(2)
    return found


def css_has(rule: str, prop: str, value_pattern: str) -> bool:
    return bool(re.search(rf"\b{re.escape(prop)}\s*:\s*{value_pattern}", rule, re.IGNORECASE))


def css_has_px(rule: str, prop: str, px: str | int) -> bool:
    return css_has(rule, prop, rf"{px}px(?:\b|;)")


def css_padding_bottom_px(rule: str) -> float | None:
    explicit = re.search(r"padding-bottom\s*:\s*([0-9.]+)px", rule, re.IGNORECASE)
    if explicit:
        return float(explicit.group(1))
    shorthand = re.search(r"(?:^|;)\s*padding\s*:\s*([^;}]+)", rule, re.IGNORECASE)
    if not shorthand:
        return None
    values = re.findall(r"(?:[0-9.]+px|(?<![\w.])0(?![\w.]))", shorthand.group(1), re.IGNORECASE)
    if not values:
        return None
    numbers = [float(value[:-2]) if value.lower().endswith("px") else 0.0 for value in values]
    return numbers[0] if len(numbers) < 3 else numbers[2]


def extract_text_segments(html: str) -> list[str]:
    no_head = re.sub(r"<head[^>]*>.*?</head>", "", html, flags=re.DOTALL | re.IGNORECASE)
    no_decision = re.sub(
        r"<[^>]*class=\"[^\"]*decision-log[^\"]*\"[^>]*>.*?</[^>]+>",
        "",
        no_head,
        flags=re.DOTALL | re.IGNORECASE,
    )
    no_style = re.sub(r"<style[^>]*>.*?</style>", "", no_decision, flags=re.DOTALL | re.IGNORECASE)
    no_style = re.sub(r"<script[^>]*>.*?</script>", "", no_style, flags=re.DOTALL | re.IGNORECASE)
    no_style = re.sub(r"<!--.*?-->", "", no_style, flags=re.DOTALL)
    return [seg.strip() for seg in re.split(r"<[^>]+>", no_style) if seg.strip()]


def text_segments_from_fragment(fragment: str) -> list[str]:
    no_style = re.sub(r"<style[^>]*>.*?</style>", "", fragment, flags=re.DOTALL | re.IGNORECASE)
    no_script = re.sub(r"<script[^>]*>.*?</script>", "", no_style, flags=re.DOTALL | re.IGNORECASE)
    no_comments = re.sub(r"<!--.*?-->", "", no_script, flags=re.DOTALL)
    return [seg.strip() for seg in re.split(r"<[^>]+>", no_comments) if seg.strip()]


def extract_div_blocks_by_class(html: str, class_name: str) -> list[str]:
    blocks: list[str] = []
    start_re = re.compile(rf"<div[^>]*class=\"[^\"]*{re.escape(class_name)}[^\"]*\"[^>]*>", re.IGNORECASE)
    tag_re = re.compile(r"<div\b[^>]*>|</div>", re.IGNORECASE)
    pos = 0
    while True:
        start = start_re.search(html, pos)
        if not start:
            break
        depth = 0
        for tag in tag_re.finditer(html, start.start()):
            if tag.group(0).lower().startswith("</div"):
                depth -= 1
                if depth == 0:
                    blocks.append(html[start.start():tag.end()])
                    pos = tag.end()
                    break
            else:
                depth += 1
        else:
            break
    return blocks


def selector_has_border(selector: str, css: str, border_prop: str) -> bool:
    pattern = re.compile(rf"{re.escape(selector)}\s*\{{[^}}]*\b{border_prop}\s*:[^;}}]+", re.IGNORECASE)
    return bool(pattern.search(css))


def has_padding_block_16(rule: str) -> bool:
    compact = re.sub(r"\s+", "", rule)
    return bool(
        re.search(r"padding-block:16px(?:;|$)", compact)
        or re.search(r"padding:16px(?:[;}]|[0-9a-zA-Z#.,()%:-]*\s)", rule)
        or re.search(r"padding:16px\s+[^;]+", rule)
    )


def normalize_package_spacing_segment(segment: str) -> str:
    cleaned = segment
    for pattern in PACKAGE_ALLOWED_SPACING_PATTERNS:
        cleaned = pattern.sub("", cleaned)
    return cleaned


def package_spacing_hits(text_segments: list[str]) -> list[str]:
    hits: list[str] = []
    for seg in text_segments:
        cleaned = normalize_package_spacing_segment(seg)
        for pattern, label in CJK_SPACE_PATTERNS:
            for hit in pattern.findall(cleaned):
                hits.append(f"{label}: {hit}")
    return hits


def validate_layout_j(html: str, css: str) -> list[str]:
    if "compact-card__prices" not in html and "compact-card__prices" not in css:
        return []

    violations: list[str] = []
    price_rule = css_rule(css, ".compact-price")
    prices_rule = css_rule(css, ".compact-card__prices")

    if re.search(r"\.compact-price\s*\+\s*\.compact-price\s*\{[^}]*border-(?:left|right)\s*:", css, re.DOTALL):
        violations.append("❌ Layout J 价格档之间仍有 border-left/right；必须用间距而不是中线分隔。")
    if re.search(r"\.compact-price[^{]*\{[^}]*border-(?:left|right)\s*:", css, re.DOTALL):
        violations.append("❌ Layout J `.compact-price` 内出现左右边线；价格档之间不能画中线。")
    if prices_rule and not has_padding_block_16(prices_rule):
        violations.append("❌ Layout J `.compact-card__prices` 上下 padding 必须统一为 16px。")
    if price_rule and not re.search(r"align-items\s*:\s*flex-end", price_rule):
        violations.append("❌ Layout J `.compact-price` 必须 `align-items:flex-end`，只负责 lab/num/unit 组内贴底对齐。")
    return violations


def package_a_runtime_errors(html: str, path: pathlib.Path) -> list[str]:
    canonical = pathlib.Path(__file__).resolve().parents[1] / "assets/package-a-room-fit.js"
    expected = canonical.read_text(encoding="utf-8").strip()
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script\s*>", html, re.I | re.S)
    for attrs, content in scripts:
        source = re.search(r"src=[\"']([^\"']+)[\"']", attrs, re.I)
        if source:
            value = source.group(1)
            candidate = pathlib.Path(value) if value.startswith('/') else path.parent / value
            if candidate.is_file() and candidate.read_text(encoding="utf-8").strip() == expected:
                return []
        elif content.strip() == expected:
            return []
    return ["❌ PACKAGE-A-ROOM-FIT-030: Layout A 必须包含完整 canonical package-a-room-fit.js；不可仅提取 DOM/CSS。"]


def validate_layout_a(html: str, css: str, approved_room_fit: bool = False) -> list[str]:
    if not has_layout_a(html):
        return []

    violations: list[str] = []
    room_text_rule = css_rule(css, ".room-text")
    room_span_rule = css_rule(css, ".room-text > span")
    head_price_rule = css_rule(css, ".card__head > div:first-child")
    head_room_rule = css_rule(css, ".card__head > div:last-child")
    body_price_rule = css_rule(css, ".card__col:first-child")
    body_room_rule = css_rule(css, ".card__col:last-child")
    if room_text_rule:
        if not css_has(room_text_rule, "display", r"inline-block"):
            violations.append("❌ Layout A `.room-text` 必须 `display:inline-block`，整块居中而不是整列撑满。")
        if not css_has(room_text_rule, "text-align", r"left"):
            violations.append("❌ Layout A `.room-text` 内部必须 `text-align:left`，避免多行房型视觉中心漂移。")
        size_pattern = r"(?:28|26|24)" if approved_room_fit else "24"
        if not re.search(r"font\s*:[^;]*" + size_pattern + r"px/1\.5", room_text_rule):
            violations.append("❌ Layout A `.room-text` 必须使用 `24px/1.5`，不要退回 28px 后靠异常换行容纳。")
        if not css_has_px(room_text_rule, "padding-left", 18) or not css_has_px(room_text_rule, "padding-right", 18):
            violations.append("❌ Layout A `.room-text` 左右内边距必须各为 `18px`。")
    ratio_rules = [
        (head_price_rule, "header 价格列", "42"),
        (head_room_rule, "header 房型列", "58"),
        (body_price_rule, "body 价格列", "42"),
        (body_room_rule, "body 房型列", "58"),
    ]
    for rule, label, ratio in ratio_rules:
        if not rule or not re.search(rf"flex\s*:\s*0\s+0\s+{ratio}%", rule):
            violations.append(f"❌ Layout A {label}必须使用 `flex:0 0 {ratio}%`；header/body divider 必须按 42/58 对位。")
    room_blocks = re.findall(r'<p[^>]*class="[^"]*room-text[^"]*"[^>]*>(.*?)</p>', html, re.DOTALL | re.IGNORECASE)
    if any("<br" in block.lower() for block in room_blocks):
        violations.append("❌ Layout A `.room-text` 禁止手工 `<br>`；使用完整房型 inline-block span 按宽度自然分行。")
    if any("（" in block or "）" in block for block in room_blocks):
        violations.append("❌ Layout A 房型序号括号默认必须统一为半角 `()`。")
    if any("<span" in block.lower() for block in room_blocks):
        if not room_span_rule or not css_has(room_span_rule, "display", r"inline-block"):
            violations.append("❌ Layout A 房型token必须声明 `.room-text > span{display:inline-block}`，同组优先同行。")
        if not room_span_rule or not css_has(room_span_rule, "white-space", r"nowrap"):
            violations.append("❌ Layout A 每个完整房型必须使用 `.room-text > span{white-space:nowrap}`，禁止名称内部自动换行。")
        for block in room_blocks:
            for span_html in re.findall(r"<span[^>]*>(.*?)</span>", block, re.DOTALL | re.IGNORECASE):
                span_text = re.sub(r"<[^>]+>", "", span_html).strip().rstrip("、/ ")
                if "、" in span_text or "/" in span_text:
                    violations.append("❌ Layout A 每个 `.room-text > span` 只能承载一个完整房型；只允许在房型之间换行。")
                    break
    return violations


def validate_layout_g(html: str, css: str) -> list[str]:
    is_g = "room-row" in html and "room-row__price" in html and "card" in html and "divider" in html
    if not is_g:
        return []

    violations: list[str] = []
    room_rule = css_rule(css, ".room-row")
    line_rule = css_rule(css, ".room-row__line")
    name_rule = css_rule(css, ".room-row__name")

    benefits_pos = html.find("class=\"benefits")
    first_divider_pos = html.find("class=\"divider")
    if first_divider_pos == -1 or (benefits_pos != -1 and first_divider_pos > benefits_pos):
        violations.append("❌ Layout G 价格区和权益区之间缺 divider；同 card 集成型需要区域划分。")
    if not re.search(r"\.rules\s*\{[^}]*border-top\s*:", css, re.DOTALL) and len(re.findall(r"class=\"divider", html)) < 2:
        violations.append("❌ Layout G 权益区和规则区之间缺 divider 或 `.rules{border-top}`。")
    if room_rule:
        if not re.search(r"align-items\s*:\s*center", room_rule):
            violations.append("❌ Layout G `.room-row` 必须 `align-items:center`，外层 row 负责在 block 中垂直居中。")
        if not re.search(r"min-height\s*:\s*48px", room_rule):
            violations.append("❌ Layout G `.room-row` 必须有统一 `min-height:48px`，避免视觉中线漂移。")
    if "room-row__line" in html:
        if not line_rule:
            violations.append("❌ Layout G 出现 `.room-row__line` 但缺对应 CSS；内层 line 必须负责价房底线对齐。")
        else:
            if not re.search(r"align-items\s*:\s*flex-end", line_rule):
                violations.append("❌ Layout G `.room-row__line` 必须 `align-items:flex-end`，只在内层处理房名和价格的视觉底线。")
            if not re.search(r"width\s*:\s*100%", line_rule):
                violations.append("❌ Layout G `.room-row__line` 必须 `width:100%`，保持左右价房布局稳定。")
    if name_rule:
        if "room-row__line" not in html:
            if not re.search(r"display\s*:\s*flex", name_rule) or not re.search(r"align-items\s*:\s*center", name_rule):
                violations.append("❌ Layout G 旧结构 `.room-row__name` 必须用 flex 垂直居中；新结构请改用 `.room-row__line` 做内层底线对齐。")
        elif not re.search(r"line-height\s*:\s*1", name_rule):
            violations.append("❌ Layout G 新结构 `.room-row__name` 必须收紧 `line-height:1`，避免底线校准受 line box 干扰。")
    return violations


def validate_layout_h(html: str, css: str) -> list[str]:
    is_h = "pkg-card__head" in html or "pkg-card__row" in html or "pkg-card__room" in html
    if not is_h:
        return []

    violations: list[str] = []
    card_rule = css_rule(css, ".pkg-card")
    head_rule = css_rule(css, ".pkg-card__head")
    head_texts_rule = css_rule(css, ".pkg-card__head-texts")
    head_price_rule = css_rule(css, ".pkg-card__head-price")
    price_text_rule = css_rule(css, ".pkg-card__price-text")
    row_rule = css_rule(css, ".pkg-card__row")
    store_rule = css_rule(css, ".pkg-card__store")
    room_rule = css_rule(css, ".pkg-card__room")

    if card_rule and not re.search(r"border\s*:\s*1px\s+solid\s+var\(--pkg-stroke", card_rule):
        violations.append("❌ Layout H `.pkg-card` 外描边必须使用 `1px solid var(--pkg-stroke, ...)`。")
    if card_rule and not css_has_px(card_rule, "border-radius", 12):
        violations.append("❌ Layout H `.pkg-card` 必须 `border-radius:12px`。")
    if head_rule and not css_has(head_rule, "align-items", r"center"):
        violations.append("❌ Layout H `.pkg-card__head` 必须垂直居中 `align-items:center`。")
    if head_texts_rule and not css_has(head_texts_rule, "align-items", r"flex-end"):
        violations.append("❌ Layout H header 价格组 `.pkg-card__head-texts` 必须 `align-items:flex-end`。")
    if head_price_rule and not re.search(r"font\s*:[^;]*48px", head_price_rule):
        violations.append("❌ Layout H header 价格数字必须是 48px。")
    if price_text_rule and not css_has(price_text_rule, "align-items", r"flex-end"):
        violations.append("❌ Layout H 明训变体 `.pkg-card__price-text` 必须 `align-items:flex-end`。")
    if store_rule:
        if not css_has_px(store_rule, "width", 297):
            violations.append("❌ Layout H 多门店行 `.pkg-card__store` 必须固定 `width:297px`。")
        if not re.search(r"border-right\s*:\s*2px\s+solid\s+var\(--pkg-inner-stroke", store_rule):
            violations.append("❌ Layout H `.pkg-card__store` 右侧内分隔线必须使用 `2px solid var(--pkg-inner-stroke, ...)`。")
        if not re.search(r"background\s*:\s*var\(--pkg-body-bg", store_rule):
            violations.append("❌ Layout H 门店列背景必须只挂在 `.pkg-card__store` 上。")
        if row_rule and not css_has_px(row_rule, "height", 89):
            violations.append("❌ Layout H 多门店标准行高必须是 `height:89px`。")
    if room_rule and re.search(r"background\s*:", room_rule):
        violations.append("❌ Layout H 房型列 `.pkg-card__room` 不应有背景填充。")

    card_blocks = extract_div_blocks_by_class(html, "pkg-card")
    for block in card_blocks:
        header_match = re.search(r"<div[^>]*class=\"[^\"]*pkg-card__head[^\"]*\"[^>]*>([\s\S]*?)</div>", block, re.IGNORECASE)
        store_texts = [
            re.sub(r"\s+", "", seg)
            for seg in text_segments_from_fragment(" ".join(re.findall(r"<div[^>]*class=\"[^\"]*pkg-card__store[^\"]*\"[^>]*>([\s\S]*?)</div>", block, re.IGNORECASE)))
            if re.sub(r"\s+", "", seg)
        ]
        if not header_match or not store_texts:
            continue
        header_text = "".join(re.sub(r"\s+", "", seg) for seg in text_segments_from_fragment(header_match.group(1)))
        unique_stores = sorted(set(store_texts))
        if len(unique_stores) == 1 and unique_stores[0] and unique_stores[0] in header_text:
            violations.append("❌ Layout H 单门店且 header 已含店名时，不应再渲染左侧 `.pkg-card__store` 门店列。")
            break
    return violations


def validate_layout_i(html: str, css: str) -> list[str]:
    is_i = "pkg-region-row" in html and "pkg-store-group" in html and "pkg-head__cell--region" in html
    if not is_i:
        return []

    violations: list[str] = []
    body_rule = css_rule(css, ".pkg-body")
    head_region_rule = css_rule(css, ".pkg-head__cell--region")
    head_store_rule = css_rule(css, ".pkg-head__cell--store")
    head_room_rule = css_rule(css, ".pkg-head__cell--room")
    region_rule = css_rule(css, ".pkg-region")
    store_rule = css_rule(css, ".pkg-store")
    room_rule = css_rule(css, ".pkg-room")

    if body_rule and not css_has_px(body_rule, "width", 710):
        violations.append("❌ Layout I `.pkg-body` 主体宽度必须是 `710px`。")
    if head_region_rule and not css_has_px(head_region_rule, "width", 154):
        violations.append("❌ Layout I 表头区域列必须固定 `154px`。")
    if head_store_rule and not css_has_px(head_store_rule, "width", 334):
        violations.append("❌ Layout I 表头门店列必须固定 `334px`。")
    if head_room_rule and not css_has_px(head_room_rule, "width", 205):
        violations.append("❌ Layout I 表头房型列必须固定 `205px`。")
    if region_rule and not css_has_px(region_rule, "width", 158):
        violations.append("❌ Layout I body 区域列必须固定 `158px`。")
    if store_rule:
        if not css_has_px(store_rule, "width", 342):
            violations.append("❌ Layout I body 门店列必须固定 `342px`。")
        if not re.search(r"padding\s*:\s*12px\s+16px", store_rule):
            violations.append("❌ Layout I 门店列内边距必须保持 `12px 16px`。")
    if room_rule:
        if not re.search(r"padding\s*:\s*12px\s+8px", room_rule):
            violations.append("❌ Layout I 房型列内边距必须保持 `12px 8px`。")
    return violations


def validate_layout_i_destination(html: str, css: str) -> list[str]:
    is_i_destination = "pkg-card__col-head" in html and "pkg-benefits-cell" in html and "pkg-rules-cell" in html
    if not is_i_destination:
        return []

    violations: list[str] = []
    card_rule = css_rule(css, ".pkg-card")
    store_rule = css_rule(css, ".pkg-store")
    benefits_rule = css_rule(css, ".pkg-benefits-cell")

    if "<div class=\"pkg-body\">" not in html:
        violations.append("❌ Layout I-destination 必须用 `.pkg-body` 包裹 `.pkg-row`，保证 zebra 计数稳定。")
    if not re.search(r"\.pkg-body\s+\.pkg-row:nth-child\(even\)\s*\{[^}]*background\s*:", css, re.DOTALL):
        violations.append("❌ Layout I-destination 偶数 zebra 必须挂在 `.pkg-body .pkg-row:nth-child(even)` 上。")
    if card_rule:
        if not css_has_px(card_rule, "width", 750):
            violations.append("❌ Layout I-destination `.pkg-card` 必须全宽 `750px`。")
        if not css_has(card_rule, "border-radius", r"0(?:px)?(?:\b|;)"):
            violations.append("❌ Layout I-destination 外层不能做圆角，必须 `border-radius:0`。")
    if store_rule and not css_has_px(store_rule, "width", 240):
        violations.append("❌ Layout I-destination 门店列必须固定 `240px`。")
    if benefits_rule and not css_has_px(benefits_rule, "width", 350):
        violations.append("❌ Layout I-destination 套餐内容列必须固定 `350px`。")
    return violations


def package_l_runtime_errors(html: str, path: pathlib.Path) -> list[str]:
    # PACKAGE-L-ROOM-FIT-035: reuse the same source-integrity check as A.
    canonical = pathlib.Path(__file__).resolve().parents[1] / "assets/package-l-room-fit.js"
    expected = canonical.read_text(encoding="utf-8").strip()
    for attrs, content in re.findall(r"<script\b([^>]*)>(.*?)</script\s*>", html, re.I | re.S):
        source = re.search(r"src=[\"']([^\"']+)[\"']", attrs, re.I)
        if source:
            candidate = pathlib.Path(source[1]) if source[1].startswith('/') else path.parent / source[1]
            if candidate.is_file() and candidate.read_text(encoding="utf-8").strip() == expected: return []
        elif content.strip() == expected: return []
    return ["❌ PACKAGE-L-ROOM-FIT-035: preserve canonical package-l-room-fit.js"]


def validate_layout_l(html: str, css: str) -> list[str]:
    if "single-price-roomlist" not in html and "single-price-roomlist" not in css:
        return []

    violations: list[str] = []
    is_oriental = bool(ORIENTAL_PACKAGE_STYLE_RE.search(html))
    root_rule = css_rule(css, ":root")
    wrap_rule = css_rule(css, ".single-price-roomlist")
    price_rule = css_rule(css, ".single-price-roomlist__price")
    nights_rule = css_rule(css, ".single-price-roomlist__nights")
    amount_rule = css_rule(css, ".single-price-roomlist__amount")
    unit_rule = css_rule(css, ".single-price-roomlist__unit")
    rooms_rule = css_rule(css, ".single-price-roomlist__rooms")
    rooms_text_rule = css_rule(css, ".single-price-roomlist__rooms p")
    combined_rule = css_rule(css, ".combined-block")
    stacked_rule = css_rule(css, ".rule.rule--stack")

    if wrap_rule:
        if not css_has_px(wrap_rule, "width", 710) or not css_has_px(wrap_rule, "height", 155):
            violations.append("❌ Layout L 主体必须是 `width:710px;height:155px`。")
        if not re.search(r"grid-template-columns\s*:\s*202px\s+486px", wrap_rule):
            violations.append("❌ Layout L 主体列宽必须是 `202px 486px`。")
        if not css_has_px(wrap_rule, "column-gap", 22):
            violations.append("❌ Layout L 左价块和右房型间距必须是 `22px`。")
        if not re.search(r"background\s*:\s*(?:var\(--p10-bg\)|#fff\b|white\b)", wrap_rule, re.IGNORECASE):
            violations.append("❌ Layout L 外层主体必须是一整块白色填充。")
        if is_oriental:
            if not css_has(wrap_rule, "border-radius", r"0(?:px)?"):
                violations.append("❌ 东方 Layout L 外层主体必须保持 `border-radius:0` 直角。")
        else:
            if not css_has_px(wrap_rule, "border-radius", 20):
                violations.append("❌ Layout L 外层主体必须 `border-radius:20px`。")
            if not css_has(wrap_rule, "overflow", r"hidden"):
                violations.append("❌ Layout L 外层主体必须 `overflow:hidden`，保持 p10 圆角底板。")
    if root_rule and "--p10-bg" in root_rule and not re.search(r"--p10-bg\s*:\s*#fff\b", root_rule, re.IGNORECASE):
        violations.append("❌ Layout L `--p10-bg` 必须是 `#fff`，整块主体白色填充。")
    if price_rule:
        if not css_has(price_rule, "position", r"relative"):
            violations.append("❌ Layout L price slab 必须 `position:relative` 以承载绝对定位文字。")
        if not css_has(price_rule, "z-index", r"1"):
            violations.append("❌ Layout L price slab 必须 `z-index:1`，避免被外层白底盖住。")
        if not css_has_px(price_rule, "height", 155):
            violations.append("❌ Layout L price slab 必须 `height:155px`。")
        expected_radius = 0 if is_oriental else 20
        radius_ok = css_has(price_rule, "border-radius", r"0(?:px)?") if expected_radius == 0 else css_has_px(price_rule, "border-radius", expected_radius)
        if not radius_ok:
            violations.append(f"❌ Layout L price slab 必须 `border-radius:{expected_radius}px`。")
        if re.search(r"display\s*:\s*flex", price_rule):
            violations.append("❌ Layout L price slab 内排版不能用 flex 居中近似，必须按 p10 绝对几何放置。")
    if nights_rule:
        if not css_has(nights_rule, "position", r"absolute") or not css_has_px(nights_rule, "top", 32):
            violations.append("❌ Layout L 晚数字必须绝对定位在 `top:32px`。")
        if not css_has(nights_rule, "text-align", r"center"):
            violations.append("❌ Layout L 晚数字必须居中。")
    if amount_rule:
        if not css_has(amount_rule, "position", r"absolute") or not css_has_px(amount_rule, "top", 78):
            violations.append("❌ Layout L 价格组必须绝对定位在 `top:78px`。")
        if not css_has(amount_rule, "align-items", r"flex-end"):
            violations.append("❌ Layout L 价格数字与 `元起` 必须 `align-items:flex-end` 底部贴齐。")
        if not css_has(amount_rule, "transform", r"translateX\(-50%\)"):
            violations.append("❌ Layout L 价格组必须 `left:50% + translateX(-50%)` 水平居中。")
    if unit_rule:
        if not re.search(r"font\s*:[^;]*/1(?:\s|\"|')", unit_rule):
            violations.append("❌ Layout L `元起` 必须使用收紧 `line-height:1`，便于和数字底部贴齐。")
        if re.search(r"translateY", unit_rule):
            violations.append("❌ Layout L `元起` 不要再用 `translateY` 上移；应与数字底部贴齐。")
    if rooms_rule:
        if not css_has_px(rooms_rule, "height", 155):
            violations.append("❌ Layout L room list 区必须保持 `height:155px`。")
        if not css_has(rooms_rule, "display", r"flex") or not css_has(rooms_rule, "align-items", r"center"):
            violations.append("❌ Layout L room list 区必须用 flex 垂直居中。")
    if rooms_text_rule:
        rooms_tag = re.search(r'<[^>]+class=["\'][^"\']*single-price-roomlist__rooms[^"\']*["\'][^>]*>', html, re.I)
        rooms_markup = rooms_tag.group(0) if rooms_tag else ""
        required_fit_attrs = {
            "data-room-fit-mode": "edge-balanced",
            "data-room-text-width": "464",
            "data-room-side-gap": "22",
        }
        for attr, expected in required_fit_attrs.items():
            if not re.search(rf'{attr}=["\']{re.escape(expected)}["\']', rooms_markup, re.I):
                violations.append(f"❌ Layout L room fit contract 缺少 `{attr}=\"{expected}\"`。")
        if not re.search(r"font\s*:\s*500\s+28px/42px", rooms_text_rule):
            violations.append("❌ Layout L room text 必须使用 `PingFang SC Medium 500 28px/42px`。")
        if re.search(r'data-room-fit-size=["\'](?:30|32)["\']', html):
            violations.append("❌ PACKAGE-L-ROOM-FIT-035: Layout L 上限28px，禁止30/32px填宽。")
        if 'data-room-name' not in html:
            violations.append("❌ PACKAGE-L-ROOM-FIT-035: preserve atomic data-room-name spans。")
        if not css_has(rooms_text_rule, "text-align", r"left"):
            violations.append("❌ Layout L 右侧房型清单默认左对齐。")
        if not re.search(r"(?:max-)?width\s*:\s*464px", rooms_text_rule):
            violations.append("❌ Layout L 右侧房型清单宽度必须收在 `464px` 内。")
    if combined_rule:
        if css_padding_bottom_px(combined_rule) != 34:
            violations.append("❌ Layout L `.combined-block` 必须保留 `padding-bottom:34px`。")
        if not re.search(r"background\s*:\s*linear-gradient\(", combined_rule, re.IGNORECASE):
            violations.append("❌ Layout L `.combined-block` 必须保留白→透明渐变背景。")
    if stacked_rule:
        if not css_has(stacked_rule, "flex-direction", r"column"):
            violations.append("❌ Layout L `.rule--stack` 必须纵向排列 key/value。")
        if not css_has_px(stacked_rule, "gap", 4):
            violations.append("❌ Layout L `.rule--stack` 的 key/value 间距必须是 4px。")
    if "赠送免费房券使用规则" in html and not re.search(
        r'<div[^>]*class="[^"]*\brule\b[^"]*\brule--stack\b[^"]*"[^>]*>[\s\S]{0,300}赠送免费房券使用规则',
        html,
        re.IGNORECASE,
    ):
        violations.append("❌ Layout L 的长“赠送免费房券使用规则”必须使用 `.rule--stack` 垂直排列。")
    if re.search(r"\.single-price-roomlist__[^{]*\{[^}]*border-(?:left|right)\s*:", css, re.DOTALL):
        violations.append("❌ Layout L 左价块和右房型之间不能加竖线，只能用 22px gap 分区。")
    l_section = re.search(
        r"<section[^>]*class=\"[^\"]*single-price-roomlist[^\"]*\"[^>]*>([\s\S]*?)</section>",
        html,
        re.IGNORECASE,
    )
    if l_section and any(seg in {"价格", "房型", "价格/房型", "价格｜房型"} for seg in text_segments_from_fragment(l_section.group(1))):
        violations.append("❌ Layout L 主体不应补 `价格/房型` 表头。")
    return violations


def validate_layout_e(html: str, css: str) -> list[str]:
    is_e = "tier__name-line" in html and "tier-benefits-module" in html
    if not is_e:
        return []

    violations: list[str] = []
    is_oriental = bool(ORIENTAL_PACKAGE_STYLE_RE.search(html))
    benefit_rule = css_exact_rule(css, ".benefit")
    tag_rule = css_exact_rule(css, ".benefit__tag")
    items_rule = css_exact_rule(css, ".benefit__items")

    if is_oriental:
        if not (css_has(benefit_rule, "display", r"grid") and css_has(benefit_rule, "grid-template-columns", r"64px\s+minmax\(0\s*,\s*1fr\)")):
            violations.append("❌ 东方 Layout E 权益必须使用 `64px + minmax(0,1fr)` 左标签右正文 grid。")
        if tag_rule and not re.search(r"(?:font\s*:[^;]*|font-size\s*:\s*)30px", tag_rule):
            violations.append("❌ 东方 Layout E 权益类别 tag 必须为30px。")
    else:
        if benefit_rule:
            if not css_has(benefit_rule, "display", r"flex"):
                violations.append("❌ Layout E 权益块必须使用 flex 组织。")
            if not css_has(benefit_rule, "flex-direction", r"column"):
                violations.append("❌ Layout E 权益必须是 vertical 排列：tag 在上、内容在下。")
        if tag_rule and not re.search(r"(?:font\s*:[^;]*|font-size\s*:\s*)32px", tag_rule):
            violations.append("❌ Layout E 权益类别 tag 需要保留 `32px` 标题感，比正文高一档。")
        if items_rule and not css_has(items_rule, "width", r"100%"):
            violations.append("❌ Layout E 权益内容区应铺满卡宽，保持 vertical list/grid 的统一左边线。")
    return violations


def validate_layout_f(html: str, css: str) -> list[str]:
    is_f = "pkg__divider" in html and "tier__category" in html and "benefit__tag" in html
    if not is_f:
        return []

    violations: list[str] = []
    header_rule = css_rule(css, ".tier__header")
    row_rule = css_rule(css, ".tier__row")
    benefit_rule = css_rule(css, ".benefit")
    items_rule = css_rule(css, ".benefit__items")

    if header_rule and not css_has_px(header_rule, "height", 78):
        violations.append("❌ Layout F header bar 高度必须是 `78px`。")
    if row_rule and not css_has(row_rule, "justify-content", r"center"):
        violations.append("❌ Layout F `类别｜房型` 行整体必须居中放置。")
    if benefit_rule:
        if not css_has(benefit_rule, "display", r"flex"):
            violations.append("❌ Layout F 共享权益必须用水平 flex 结构。")
        if css_has(benefit_rule, "flex-direction", r"column"):
            violations.append("❌ Layout F 共享权益不能用 E 的 vertical 排列；tag 必须在左、内容在右。")
    if items_rule:
        if not css_has(items_rule, "display", r"flex"):
            violations.append("❌ Layout F 权益内容列必须是独立 flex 容器。")
        if not css_has(items_rule, "flex-direction", r"column"):
            violations.append("❌ Layout F 权益内容项必须在右侧纵向堆叠。")
    return violations


def validate_shared_rules(html: str, css: str) -> list[str]:
    if "shared-rule" not in html and "shared-rule" not in css:
        return []

    violations: list[str] = []
    rules_rule = css_rule(css, ".shared-rules")
    row_rule = css_rule(css, ".shared-rule")
    key_rule = css_rule(css, ".shared-rule__key")

    if "--rule-key-width" in rules_rule or "--rule-key-width" in key_rule:
        violations.append("❌ shared rules 禁止 `--rule-key-width` 固定标题列；value 必须紧跟本行 key。")
    if re.search(r"\bwidth\s*:\s*\d+(?:\.\d+)?px", key_rule):
        violations.append("❌ `.shared-rule__key` 不能使用固定 px 宽度；短标题后会形成大空档。")
    if re.search(r"\bflex(?:-basis)?\s*:[^;]*(?:\d+(?:\.\d+)?px|var\(--rule-key-width\))", key_rule):
        violations.append("❌ `.shared-rule__key` 不能使用固定 flex-basis；应使用 `flex:0 0 auto`。")
    if not re.search(r"(?:^|;)\s*(?:gap|column-gap)\s*:\s*8px(?:\s*;|\s*$)", row_rule):
        violations.append("❌ `.shared-rule` 的 key/value 必须显式使用 `gap:8px`。")
    parser = SharedRuleParser()
    parser.feed(html)
    for row in parser.rows:
        key_text = normalize_benefit_tag_text("".join(row["key"]))
        if not row["has_key"] or not key_text:
            violations.append(
                "❌ `.shared-rule` 不能使用空标题另起一行；无标题补充说明必须放回上一条 `.shared-rule__value`。"
            )
    return violations


def validate_benefit_tag_spacing(html: str, css: str) -> list[str]:
    """Keep benefit labels readable; rules intentionally use a tighter 8px gap."""
    violations: list[str] = []
    if re.search(r'class=[\"\'][^\"\']*\bshared-benefit(?=[\s\"\'])', html) or re.search(r"\.shared-benefit(?![\w-])", css):
        row_rule = css_rule(css, ".shared-benefit")
        items_rule = css_rule(css, ".shared-benefit__content>div+div") or css_rule(
            css, ".shared-benefit__content > div + div"
        )
        if not css_has_px(row_rule, "gap", 12):
            violations.append("❌ 当前 package 自带 `.shared-benefit` 标签与正文必须保持该 asset 的 `gap:12px`。")
        if items_rule and not css_has_px(items_rule, "margin-top", 12):
            violations.append("❌ `.shared-benefit__content` 同类别多项之间必须使用 `margin-top:12px`。")
    if "combined-block" in html and "benefit__tag" in html:
        row_rule = css_rule(css, ".benefit")
        items_rule = css_rule(css, ".benefit__content>div+div") or css_rule(
            css, ".benefit__content > div + div"
        )
        is_layout_l = "single-price-roomlist" in html or "single-price-roomlist" in css
        is_layout_a = has_layout_a(html)
        is_layout_b = (
            ("cell--price-head" in html or "cell--price-head" in css)
            and ("cell--room-head" in html or "cell--room-head" in css)
        )
        # `combined-block` is shared by several families and cannot identify B.
        # Only enforce the legacy A/B/L spacing rules when their own structure is present;
        # every other family is protected by selected-asset fidelity instead.
        if is_layout_a or is_layout_l or is_layout_b:
            expected_gap = 20 if is_layout_b else 12
            expected_item_gap = 10 if is_layout_l else 12
            if row_rule and not css_has_px(row_rule, "gap", expected_gap):
                violations.append(f"❌ 当前 package `.benefit` 标签与正文必须保持该 asset 的 `gap:{expected_gap}px`。")
            if items_rule and not css_has_px(items_rule, "margin-top", expected_item_gap):
                violations.append(f"❌ `.benefit__content` 同类别多项必须保持该 asset 的 `margin-top:{expected_item_gap}px`。")
    return violations


def validate_oriental_style(html: str, css: str) -> list[str]:
    if not ORIENTAL_PACKAGE_STYLE_RE.search(html):
        return []

    violations: list[str] = []
    compact_html = re.sub(r"\s+", "", html)
    compact_path = re.sub(r"\s+", "", ORIENTAL_HEADER_PATH)
    uses_canonical_component = (
        'data-oriental-header-component="canonical-mask-v1"' in html
        and "data:image/svg+xml" in css
    )
    is_headerless_layout_l = "single-price-roomlist" in html
    if not is_headerless_layout_l and compact_path not in compact_html and not uses_canonical_component:
        violations.append("❌ 东方 package header 未使用核准的双曲线 SVG path；禁止用普通圆角近似。")

    if not re.search(r'--oriental-content-font\s*:\s*[^;]*Sky Heart Clear Serif SC', css, re.IGNORECASE):
        violations.append("❌ 东方 package 缺少 `--oriental-content-font` Sky Heart 字体变量。")
    if not re.search(r'font-family\s*:\s*var\(--oriental-content-font\)', css, re.IGNORECASE):
        violations.append("❌ 东方 package 根范围未应用 `font-family:var(--oriental-content-font)`。")

    header_copy_selectors = []
    if re.search(r'class=["\'][^"\']*\bcard__head-price\b', html, re.IGNORECASE):
        header_copy_selectors.append(".card__head > div")
    if re.search(r'class=["\'][^"\']*\boriental-table-row--head\b', html, re.IGNORECASE):
        header_copy_selectors.append(".oriental-table-row--head .oriental-cell")
    if re.search(r'class=["\'][^"\']*\boriental-header-copy\b', html, re.IGNORECASE):
        header_copy_selectors.append(".oriental-header-copy")
    if header_copy_selectors:
        if not re.search(
            r'--oriental-header-font\s*:\s*[^;]*PingFang SC[^;]*sans-serif',
            css,
            re.IGNORECASE,
        ):
            violations.append("❌ 东方 package 缺少 `--oriental-header-font` PingFang SC 字体变量。")
        for selector in header_copy_selectors:
            rule = css_rule(css, selector)
            if "var(--oriental-header-font)" not in rule:
                violations.append(f"❌ 东方 package header 文案必须使用 PingFang header token（{selector}）。")

    if (
        re.search(r'class=["\'][^"\']*\btier__header\b', html, re.IGNORECASE)
        and re.search(r'class=["\'][^"\']*\btier__price\b', html, re.IGNORECASE)
    ):
        lab_rule = css_rule(css, ".tier__price .lab")
        num_rule = css_rule(css, ".tier__price .num")
        if "PingFang SC" not in lab_rule and "var(--oriental-header-font)" not in lab_rule:
            violations.append("❌ 东方 Layout E header 的晚数/单位汉字必须使用 PingFang SC。")
        if "Sky Heart Clear Serif SC" not in num_rule and "var(--oriental-content-font)" not in num_rule:
            violations.append("❌ 东方 Layout E header 的价格数字必须使用 Sky Heart。")

    is_layout_n = "pkg-dense-card" in html and "pkg-dense-body" in html
    tag_blocks = re.findall(
        r'<div[^>]*class=["\'][^"\']*benefit[^"\']*tag[^"\']*["\'][^>]*>(.*?)</div>',
        html,
        re.DOTALL | re.IGNORECASE,
    )
    if not is_layout_n and tag_blocks and any(not re.search(r'<(?:img|svg)\b', block, re.IGNORECASE) for block in tag_blocks):
        violations.append("❌ 东方 package 每个权益类别名称后都必须紧跟 icon。")

    food_icons = re.findall(r'<(?:img|svg)\b[^>]*data-benefit-icon=["\']food["\'][^>]*>', html, re.IGNORECASE)
    if food_icons:
        food_rule = css_rule(css, ".oriental-benefit__icon--food") or css_rule(css, ".food-icon")
        if not css_has(food_rule, "transform", r"rotate\(-45deg\)"):
            violations.append("❌ 东方 package 的食类 icon 必须固定逆时针旋转 45°（rotate(-45deg)）。")

    role_checks = [
        (".oriental-benefit__label", "Sky Heart Clear Serif SC", "权益类别名必须使用 Sky Heart"),
        (".oriental-benefit__content", "PingFang SC", "权益正文必须保持 PingFang"),
        (".shared-rule__key", "Sky Heart Clear Serif SC", "规则标题必须使用 Sky Heart"),
        (".shared-rule__value", "PingFang SC", "规则正文必须保持 PingFang"),
    ]
    for selector, family, message in role_checks:
        if selector[1:] in html or selector in css:
            rule = css_rule(css, selector)
            accepts_oriental_var = family == "Sky Heart Clear Serif SC" and "var(--oriental-content-font)" in rule
            if family.lower() not in rule.lower() and not accepts_oriental_var:
                violations.append(f"❌ 东方 package {message}（{selector}）。")
    if re.search(r'data-layout=["\']B["\']', html, re.IGNORECASE):
        benefit_content_rule = css_rule(css, ".oriental-benefit__content")
        if benefit_content_rule and not css_has(benefit_content_rule, "gap", r"12px"):
            violations.append("❌ 东方 Package B 同类别权益正文项目必须保持 asset 的 gap:12px。")
    return violations


def validate_rule_hotel_entity(html: str, css: str) -> list[str]:
    if not re.search(r'<[^>]+class=["\'][^"\']*\bpkg-rule-hotel\b[^"\']*["\']', html, re.IGNORECASE):
        return []

    violations: list[str] = []
    if not re.search(r'class=["\'][^"\']*pkg-rule-hotel[^"\']*["\'][^>]*data-rule-entity=["\']hotel["\']', html, re.IGNORECASE):
        violations.append("❌ 使用规则中的门店名称必须同时使用 `.pkg-rule-hotel` 和 `data-rule-entity=\"hotel\"` 语义标记。")

    hotel_rule = css_rule(css, ".pkg-rule-hotel")
    if not re.search(r"font-weight\s*:\s*(?:600|700|800|900|bold)", hotel_rule, re.IGNORECASE):
        violations.append("❌ 使用规则中的门店名称必须加粗（`.pkg-rule-hotel` font-weight 至少 600）。")
    if not re.search(r"color\s*:\s*var\(--pkg-rule-key-color\)", hotel_rule, re.IGNORECASE):
        violations.append("❌ `.pkg-rule-hotel` 必须使用 `var(--pkg-rule-key-color)`，与规则标题同色。")

    key_rules = " ".join(filter(None, (
        css_rule(css, ".pkg-dense-rule__key"),
        css_rule(css, ".shared-rule__key"),
        css_rule(css, ".rule__key"),
    )))
    if not re.search(r"color\s*:\s*var\(--pkg-rule-key-color\)", key_rules, re.IGNORECASE):
        violations.append("❌ 规则标题也必须使用 `var(--pkg-rule-key-color)`，才能与门店名称保持同色。")
    return violations


def validate(path: pathlib.Path) -> list[str]:
    html = read_html(path)
    html_without_comments = re.sub(r"<!--.*?-->", "", html, flags=re.DOTALL)
    css = extract_style_blocks(html)
    text_segments = extract_text_segments(html)
    violations: list[str] = []

    for tag in re.findall(r'<[^>]+\bdata-layout=["\']O["\'][^>]*>', html_without_comments, flags=re.I):
        if not re.search(r'\bdata-package-style=["\']modern["\']', tag, flags=re.I):
            violations.append("❌ Layout O 仅适用于现代风格，必须声明 data-package-style=modern。")

    if re.findall(r"border[\w-]*\s*:\s*[^;{}]*\b(dashed|dotted)\b", css):
        violations.append("❌ 用了 dashed/dotted 隔断线；package 统一只能用 solid。")

    is_layout_e = "tier__name-line" in html and "tier-benefits-module" in html

    if selector_has_border(".combined-block", css, "border-top"):
        violations.append("❌ `.combined-block` 顶部出现隔断线；price/room → benefits 之间不能加线。")

    benefit_selectors = [".benefit-list"] if is_layout_e else [".benefits", ".benefit", ".benefit-list"]
    for benefit_selector in benefit_selectors:
        if selector_has_border(benefit_selector, css, "border-top"):
            violations.append(f"❌ `{benefit_selector}` 出现顶部隔断线；权益块顶部不应加线。")
        if selector_has_border(benefit_selector, css, "border-bottom"):
            violations.append(f"❌ `{benefit_selector}` 出现底部隔断线；隔断线应只放在 benefits → rules 之间的独立 divider。")

    for pattern in PRICE_REVERSED_PATTERNS:
        bad = pattern.findall(html_without_comments)
        if bad:
            violations.append(
                f"❌ 价格顺序异常：{bad[:3]}；必须统一整理为 `N天M晚1234元起` / `N晚1234元起`。"
            )
            break

    for pattern in PRICE_LIANZHU_PATTERNS:
        bad = pattern.findall(html_without_comments)
        if bad:
            violations.append(
                f"❌ 价格文案含“连住”：{bad[:3]}；价格结构里只保留核心晚数，不带“连住”。"
            )
            break

    bullet_hits = RULE_BULLET_PATTERN.findall(html_without_comments)
    if bullet_hits:
        violations.append("❌ rules 文案前带 `●/•`；package rules 起头必须去掉 bullet。")

    cjk_space_hits = package_spacing_hits(text_segments)
    if cjk_space_hits:
        violations.append(
            f"❌ 中文/数字/Latin/｜ 两侧出现多余空格，例如 {cjk_space_hits[:4]}。"
        )

    middledot_hits: list[str] = []
    for seg in text_segments:
        middledot_hits.extend(MIDDLEDOT_PATTERN.findall(seg))
    if middledot_hits:
        violations.append(
            f"❌ `·` 两侧出现空格，例如 {middledot_hits[:4]}；必须紧贴原文。"
        )

    approved_room_fit = False
    plan_path = path.parent / 'asset-plan.json'
    if plan_path.is_file():
        try:
            plan = json.loads(plan_path.read_text(encoding='utf-8'))
            approved_room_fit = any(
                pathlib.Path(str(module.get('asset', ''))).name == 'package-A-oriental.html'
                and any(
                    override.get('selector') == '.room-text'
                    and override.get('property') == 'font'
                    and override.get('source') == 'user-current-turn'
                    and str(override.get('quote', '')).strip()
                    and str(override.get('reason', '')).strip()
                    for override in module.get('allowed_css_overrides', [])
                ) for module in plan.get('modules', [])
            )
        except (ValueError, OSError, TypeError, AttributeError):
            approved_room_fit = False
    if has_layout_a(html):
        runtime_errors = package_a_runtime_errors(html, path)
        if not approved_room_fit:
            violations.extend(runtime_errors)
        approved_room_fit = approved_room_fit or not runtime_errors
    violations.extend(validate_layout_a(html, css, approved_room_fit))
    violations.extend(validate_layout_j(html, css))
    violations.extend(validate_layout_g(html, css))
    violations.extend(validate_layout_h(html, css))
    violations.extend(validate_layout_i(html, css))
    violations.extend(validate_layout_i_destination(html, css))
    if "single-price-roomlist__rooms" in html:
        violations.extend(package_l_runtime_errors(html, path))
    violations.extend(validate_layout_l(html, css))
    violations.extend(validate_layout_e(html, css))
    violations.extend(validate_layout_f(html, css))
    violations.extend(validate_benefit_tag_spacing(html, css))
    violations.extend(validate_benefit_category_normalization(html_without_comments))
    violations.extend(validate_shared_rules(html, css))
    violations.extend(validate_oriental_style(html, css))
    violations.extend(validate_rule_hotel_entity(html, css))
    violations.extend(validate_final_package_semantics(html_without_comments))
    violations.extend(_scope_module.validate_project_benefit_scope(html_without_comments,path))

    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate hotel poster package HTML.")
    parser.add_argument("paths", nargs="+", help="HTML files to validate")
    args = parser.parse_args()

    failed = False
    for raw_path in args.paths:
        path = pathlib.Path(raw_path).expanduser()
        if not path.exists():
            print(f"[missing] {path}", file=sys.stderr)
            failed = True
            continue
        if path.suffix.lower() != ".html":
            print(f"[skip] {path} (not html)")
            continue

        violations = validate(path)
        if violations:
            failed = True
            print(f"\n=== {path} ===")
            for item in violations:
                print(item)
        else:
            print(f"[ok] {path}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
