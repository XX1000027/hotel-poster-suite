#!/usr/bin/env python3
"""
hotel-poster module validator for Codex manual-hook usage.

Usage:
  python3 poster-module-validator.py hero /abs/path/to/file.html
  python3 poster-module-validator.py full-poster /abs/path/to/file.html
  python3 poster-module-validator.py package /abs/path/to/file.html
  python3 poster-module-validator.py zone1 /abs/path/to/file.html
  python3 poster-module-validator.py zone2 /abs/path/to/file.html
  python3 poster-module-validator.py public-area /abs/path/to/file.html
  python3 poster-module-validator.py rooms /abs/path/to/file.html
  python3 poster-module-validator.py notice /abs/path/to/file.html
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import re
import sys
from html.parser import HTMLParser


ATOMIC_PACKAGE_VALIDATOR = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/scripts/validate_package_html.py"


HEX_BLACK_RE = re.compile(r"#000(?![0-9a-fA-F])|#000000")
MIDDLEDOT_RE = re.compile(r"[一-鿿A-Za-z][ \t]+·|·[ \t]+[一-鿿A-Za-z]")
ORIENTAL_VARIANT_RE = re.compile(r"data-style-variant\s*=\s*([\"'])oriental\1", re.IGNORECASE)

CJK_SPACE_PATTERNS = [
    re.compile(r"[一-鿿] +\d"),
    re.compile(r"\d +[一-鿿]"),
    re.compile(r"[一-鿿] +[A-Za-z]"),
    re.compile(r"[A-Za-z] +[一-鿿]"),
    re.compile(r"[一-鿿0-9] +[｜]"),
    re.compile(r"[｜] +[一-鿿0-9]"),
]

PACKAGE_ALLOWED_SPACING_PATTERNS = [
    re.compile(r"\d{4}/\d{1,2}/\d{1,2}\s*-\s*(?:\d{4}/)?\d{1,2}/\d{1,2}"),
    re.compile(r"(?:暑期|春节|元旦|清明|五一|端午|中秋|国庆)?\s*\d+\s*晚\s+\d+\s*店(?:通用|通兑)"),
    re.compile(r"(?:在线)?(?:补差|加价)\s*\d+\s*元(?:/[一-鿿A-Za-z]+)?"),
    re.compile(r"\d+\s*元(?:/[一-鿿A-Za-z]+)"),
]


class VisibleModuleTextParser(HTMLParser):
    """Collect visible text with its inherited data-copy-module owner."""

    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self, include_aria_hidden: bool = False) -> None:
        super().__init__(convert_charrefs=True)
        self.include_aria_hidden = include_aria_hidden
        self.stack: list[tuple[str | None, bool]] = []
        self.items: list[tuple[str | None, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        parent_module = self.stack[-1][0] if self.stack else None
        parent_skip = self.stack[-1][1] if self.stack else False
        module = values.get("data-copy-module") or parent_module
        skip = parent_skip or tag.lower() in {"head", "style", "script", "template"} or "hidden" in values or (not self.include_aria_hidden and values.get("aria-hidden") == "true")
        if tag.lower() not in self.VOID:
            self.stack.append((module, skip))

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() not in self.VOID and self.stack:
            self.stack.pop()

    def handle_data(self, data: str) -> None:
        text = data.strip()
        module, skip = self.stack[-1] if self.stack else (None, False)
        if text and not skip:
            self.items.append((module, text))


def visible_module_text(html: str, *, include_aria_hidden: bool = False) -> list[tuple[str | None, str]]:
    parser = VisibleModuleTextParser(include_aria_hidden=include_aria_hidden)
    parser.feed(html)
    return parser.items


def read_html(path: pathlib.Path) -> str:
    html = path.read_text(encoding="utf-8")
    linked_css: list[str] = []
    for href in re.findall(r"<link[^>]+rel=[\"']stylesheet[\"'][^>]+href=[\"']([^\"']+)[\"']", html, re.IGNORECASE):
        if re.search(r"^[a-z]+://", href, re.IGNORECASE):
            continue
        css_path = (path.parent / href).resolve()
        try:
            linked_css.append(css_path.read_text(encoding="utf-8"))
        except OSError:
            continue
    if linked_css:
        html += "\n<style data-validator-linked-css>\n" + "\n".join(linked_css) + "\n</style>\n"
    return html


def style_blocks(html: str) -> str:
    return "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.DOTALL | re.IGNORECASE))


def has_oriental_variant(html: str) -> bool:
    """Detect an actual DOM style declaration, not CSS selectors or comments."""
    markup = re.sub(r"<style[^>]*>.*?</style>", "", html, flags=re.DOTALL | re.IGNORECASE)
    markup = re.sub(r"<script[^>]*>.*?</script>", "", markup, flags=re.DOTALL | re.IGNORECASE)
    markup = re.sub(r"<!--.*?-->", "", markup, flags=re.DOTALL)
    return bool(ORIENTAL_VARIANT_RE.search(markup))


def css_rule(css: str, selector: str) -> str:
    match = re.search(rf"{re.escape(selector)}\s*\{{([^}}]*)\}}", css, re.DOTALL | re.IGNORECASE)
    return match.group(1) if match else ""


def css_exact_rule(css: str, selector: str) -> str:
    """Return the last declaration whose comma-separated selector exactly matches."""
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
    return css_has(rule, prop, rf"{px}\s*px(?:\b|;)")


def css_has_padding_top_px(rule: str, px: str | int) -> bool:
    if css_has_px(rule, "padding-top", px):
        return True
    return bool(re.search(rf"\bpadding\s*:\s*{px}\s*px(?:\s|;)", rule, re.IGNORECASE))


def css_color_value(rule: str) -> str:
    match = re.search(r"\bcolor\s*:\s*([^;{}]+)", rule, re.IGNORECASE)
    return re.sub(r"\s+", "", match.group(1)).lower() if match else ""


def css_numeric_px(rule: str, prop: str) -> float | None:
    match = re.search(rf"\b{re.escape(prop)}\s*:\s*([0-9.]+)\s*px", rule, re.IGNORECASE)
    return float(match.group(1)) if match else None


def has_class(html: str, class_name: str) -> bool:
    return bool(re.search(rf'class="[^"]*(?<![\w-]){re.escape(class_name)}(?![\w-])[^"]*"', html))


def text_segments(html: str) -> list[str]:
    no_head = re.sub(r"<head[^>]*>.*?</head>", "", html, flags=re.DOTALL | re.IGNORECASE)
    no_style = re.sub(r"<style[^>]*>.*?</style>", "", no_head, flags=re.DOTALL | re.IGNORECASE)
    no_script = re.sub(r"<script[^>]*>.*?</script>", "", no_style, flags=re.DOTALL | re.IGNORECASE)
    no_comments = re.sub(r"<!--.*?-->", "", no_script, flags=re.DOTALL)
    no_decision = re.sub(
        r"<[^>]*class=\"[^\"]*decision-log[^\"]*\"[^>]*>.*?</[^>]+>",
        "",
        no_comments,
        flags=re.DOTALL | re.IGNORECASE,
    )
    return [seg.strip() for seg in re.split(r"<[^>]+>", no_decision) if seg.strip()]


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


def extract_element_blocks_by_class(html: str, class_pattern: str, tags: str = r"div|section|article") -> list[str]:
    blocks: list[str] = []
    block_re = re.compile(
        rf"<(?P<tag>{tags})\b[^>]*class=\"[^\"]*(?:{class_pattern})[^\"]*\"[^>]*>[\s\S]*?</(?P=tag)>",
        re.IGNORECASE,
    )
    for match in block_re.finditer(html):
        blocks.append(match.group(0))
    return blocks


def is_zone2_geometry_asset(path: pathlib.Path) -> bool:
    if "hotel-poster-zone2-facilities/assets" not in str(path):
        return False
    return bool(re.match(r"f(?:[1-9]|4plus1)\.html$", path.name) or path.name == "zone2-title-placement-demo.html")


def has_zone2_module_title(html: str) -> bool:
    title_classes = [
        "z2__title",
        "pub__facility-title",
        "facility-section__title",
        "facility-title",
        "zone2-title",
    ]
    return any(has_class(html, cls) for cls in title_classes)


def has_zone2_content(html: str) -> bool:
    return bool(
        re.search(
            r'class="[^"]*(?:\bz2\b|facility|facility-grid|facility-4p1|f3a|f3b|f3c|f6|f8)[^"]*"',
            html,
            re.IGNORECASE,
        )
    )


def has_zone1_zone2_spacing_100(html: str, css: str) -> bool:
    spacing_patterns = [
        r"\.z2\b[^{]*\{[^}]*padding-top\s*:\s*100px",
        r"\.z2\b[^{]*\{[^}]*margin-top\s*:\s*100px",
        r"\.zone2\b[^{]*\{[^}]*padding-top\s*:\s*100px",
        r"\.zone2\b[^{]*\{[^}]*margin-top\s*:\s*100px",
        r"\.z1\b[^{]*\{[^}]*padding-bottom\s*:\s*100px",
        r"\.zone1\b[^{]*\{[^}]*padding-bottom\s*:\s*100px",
        r'class="[^"]*(?<![\w-])(?:z2|zone2)(?![\w-])[^"]*"[^>]*style="[^"]*(?:padding-top|margin-top)\s*:\s*100px',
        r'class="[^"]*(?<![\w-])(?:z1|zone1)(?![\w-])[^"]*"[^>]*style="[^"]*padding-bottom\s*:\s*100px',
    ]
    joined = css + "\n" + html
    return any(re.search(pattern, joined, re.IGNORECASE | re.DOTALL) for pattern in spacing_patterns)


def has_full_module_padding_top_100(html: str, css: str, class_name: str) -> bool:
    class_attr_matches = re.findall(r'class="([^"]*)"', html, flags=re.IGNORECASE)
    matching_class_attrs = [
        class_attr for class_attr in class_attr_matches
        if re.search(rf"(?<![\w-]){re.escape(class_name)}(?![\w-])", class_attr)
    ]
    if not matching_class_attrs:
        return True

    exact_rule = css_rule(css, f".{class_name}")
    if exact_rule and css_has_padding_top_px(exact_rule, 100):
        return True

    section_rule = css_rule(css, ".section")
    if section_rule and css_has_padding_top_px(section_rule, 100):
        if any(re.search(r'(?<![\w-])section(?![\w-])', class_attr) for class_attr in matching_class_attrs):
            return True

    inline_patterns = [
        rf'class="[^"]*(?<![\w-]){re.escape(class_name)}(?![\w-])[^"]*"[^>]*style="[^"]*padding-top\s*:\s*100px',
        rf'style="[^"]*padding-top\s*:\s*100px[^"]*"[^>]*class="[^"]*(?<![\w-]){re.escape(class_name)}(?![\w-])[^"]*"',
    ]
    return any(re.search(pattern, html, re.IGNORECASE | re.DOTALL) for pattern in inline_patterns)


def notice_bottom_padding_px(rule: str) -> float | None:
    explicit = re.search(r"padding-bottom\s*:\s*([0-9.]+)px", rule, re.IGNORECASE)
    if explicit:
        return float(explicit.group(1))
    shorthand = re.search(r"(?:^|;)\s*padding\s*:\s*([^;}]+)", rule, re.IGNORECASE)
    if not shorthand:
        return None
    tokens = re.findall(r"(?:[0-9.]+px|(?<![\w.])0(?![\w.]))", shorthand.group(1), re.IGNORECASE)
    if not tokens:
        return None
    numbers = [float(token[:-2]) if token.lower().endswith("px") else 0.0 for token in tokens]
    if len(numbers) == 1:
        return numbers[0]
    if len(numbers) == 2:
        return numbers[0]
    return numbers[2]


def has_notice_bottom_padding_min(html: str, css: str, minimum: float = 80) -> bool:
    if not has_class(html, "notice-section"):
        return True
    notice_rule = css_rule(css, ".notice-section")
    if notice_rule and (notice_bottom_padding_px(notice_rule) or 0) >= minimum:
        return True
    inline = re.search(
        r'class="[^"]*(?<![\w-])notice-section(?![\w-])[^"]*"[^>]*style="[^"]*padding-bottom\s*:\s*([0-9.]+)px',
        html, re.IGNORECASE | re.DOTALL,
    )
    return bool(inline and float(inline.group(1)) >= minimum)


def check_common_text_spacing(segments: list[str]) -> list[str]:
    violations: list[str] = []
    cjk_hits: list[str] = []
    for seg in segments:
        for pattern in CJK_SPACE_PATTERNS:
            cjk_hits.extend(pattern.findall(seg))
    if cjk_hits:
        violations.append(f"❌ 中文/数字/Latin/｜ 两侧出现多余空格，例如 {cjk_hits[:4]}。")
    middledot_hits: list[str] = []
    for seg in segments:
        middledot_hits.extend(MIDDLEDOT_RE.findall(seg))
    if middledot_hits:
        violations.append(f"❌ `·` 两侧出现空格，例如 {middledot_hits[:4]}；必须紧贴原文。")
    return violations


class TitleWrapParser(HTMLParser):
    """Scope ordinary headings by owner; canonical opener belongs to Full Poster."""

    def __init__(self, module: str | None, exempt_classes: list[str]) -> None:
        super().__init__(convert_charrefs=True)
        self.module = module
        self.exempt = set(exempt_classes)
        self.stack = []
        self.violations = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        classes = set((values.get('class') or '').split())
        parent = self.stack[-1] if self.stack else {}
        owner = values.get('data-copy-module') or values.get('data-module-title') or parent.get('owner')
        skip = parent.get('skip', False) or tag in {'head', 'script', 'style', 'template'}
        canonical_opener = (
            'opener__name' in classes
            and bool(parent.get('classes', set()) & {'heading', 'opener', 'zone1-opener', 'modern-opener'})
            and owner in {None, 'zone1'}
            and 'data-zone1-copy-title' not in values
            and not classes & {'section-copy__title', 'story-title', 'copy-title'}
        )
        heading = tag in {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'} or 'data-zone1-copy-title' in values or bool(classes & {'section-copy__title', 'story-title', 'copy-title'})
        in_scope = self.module is None or owner is None or owner == self.module or (self.module == 'public-area' and owner in {'zone1', 'zone2'})
        checked = heading and in_scope and not skip and not canonical_opener and not bool(classes & self.exempt)
        if tag == 'br' and not skip:
            for node in self.stack:
                if node['checked'] and not node['reported']:
                    self.violations.append(f"❌ 标题内含 `<br>` 强制换行：`{node['tag']}`。")
                    node['reported'] = True
        if tag not in VisibleModuleTextParser.VOID:
            self.stack.append(dict(tag=tag, owner=owner, classes=classes, skip=skip, checked=checked, reported=False))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VisibleModuleTextParser.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag not in VisibleModuleTextParser.VOID and self.stack:
            self.stack.pop()


def check_title_wrap(html: str, exempt_classes: list[str] | None = None, *, module: str | None = None) -> list[str]:
    parser = TitleWrapParser(module, exempt_classes or [])
    parser.feed(html)
    return parser.violations


def check_width(html: str, allowed_widths: list[int]) -> list[str]:
    for width in allowed_widths:
        if re.search(rf"width\s*:\s*{width}\s*px", html):
            return []
    return [f"❌ 未检测到期望宽度 {allowed_widths}px。"]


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


def package_spacing_hits(segments: list[str]) -> list[str]:
    hits: list[str] = []
    for seg in segments:
        cleaned = normalize_package_spacing_segment(seg)
        for pattern in CJK_SPACE_PATTERNS:
            hits.extend(pattern.findall(cleaned))
    return hits


def validate_package_layout_j(html: str, css: str) -> list[str]:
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
    if prices_rule and not re.search(r"align-items\s*:\s*center", prices_rule):
        violations.append("❌ Layout J `.compact-card__prices` 必须 `align-items:center`，负责整组价格在白色 row 中垂直居中。")
    if price_rule and not re.search(r"align-items\s*:\s*flex-end", price_rule):
        violations.append("❌ Layout J `.compact-price` 必须 `align-items:flex-end`，只负责 lab/num/unit 组内贴底对齐。")
    return violations


def validate_package_paren_notes(html: str, css: str) -> list[str]:
    body = re.sub(r"<head[^>]*>.*?</head>", "", html, flags=re.DOTALL | re.IGNORECASE)
    price_note_uses_paren_class = re.search(
        r"class=\"[^\"]*price-note[^\"]*\"[\s\S]{0,200}?class=\"[^\"]*(?:paren-note|benefit__paren|rule__paren)[^\"]*\"",
        body,
        re.IGNORECASE,
    )
    violations: list[str] = []
    if price_note_uses_paren_class:
        violations.append("❌ package 价格档绑定短说明（如 `（含双早）`）不应套 `.paren-note/.benefit__paren/.rule__paren`；它属于 `.price-note`，保持普通字重。")

    package_info_blocks: list[str] = []
    for class_name in ["benefit", "benefit__items", "rules"]:
        package_info_blocks.extend(extract_div_blocks_by_class(body, class_name))
    benefit_or_rule_has_paren = any(re.search(r"（[^）]+）", block) for block in package_info_blocks)
    if not benefit_or_rule_has_paren:
        return violations

    if not re.search(r"class=\"[^\"]*(?:paren-note|benefit__paren|rule__paren)[^\"]*\"", body):
        violations.append("❌ package 权益/规则中有括号补充说明，但未检测到 `.paren-note` / `.benefit__paren` / `.rule__paren` 包裹样式。")
        return violations

    paren_rule = css_rule(css, ".paren-note") or css_rule(css, ".benefit__paren") or css_rule(css, ".rule__paren")
    if not paren_rule:
        violations.append("❌ package 括号补充说明有 class，但 CSS 中未定义对应样式。")
        return violations

    if not re.search(r"font-weight\s*:\s*(?:500|600|medium|var\()", paren_rule, re.IGNORECASE):
        violations.append("❌ package 括号补充说明必须比正文粗一档，建议 `font-weight:500`。")
    if re.search(r"font-size\s*:\s*(?:1[0-9]|2[0-2])px", paren_rule):
        violations.append("❌ package 括号补充说明不应缩小字号；必须与正文同字号。")
    if re.search(r"color\s*:\s*(?:#[89a-fA-F]|rgba\([^)]*,\s*0\.[0-7]\)|#[0-9a-fA-F]{3,6})", paren_rule) and "inherit" not in paren_rule:
        violations.append("❌ package 括号补充说明不应弱化成灰色脚注；颜色应 `inherit` 或与正文同色。")
    return violations


def validate_package_shared_rules(html: str, css: str) -> list[str]:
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
    return violations


def validate_package_layout_a(html: str, css: str) -> list[str]:
    spec = importlib.util.spec_from_file_location("package_layout_identity", ATOMIC_PACKAGE_VALIDATOR.with_name("package_layout_identity.py"))
    identity = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(identity)
    if not identity.has_layout_a(html):
        return []

    violations: list[str] = []
    room_text_rule = css_rule(css, ".room-text")
    room_span_rule = css_rule(css, ".room-text > span")
    if room_text_rule:
        if not css_has(room_text_rule, "display", r"inline-block"):
            violations.append("❌ Layout A `.room-text` 必须 `display:inline-block`，整块居中而不是整列撑满。")
        if not css_has(room_text_rule, "text-align", r"left"):
            violations.append("❌ Layout A `.room-text` 内部必须 `text-align:left`，避免多行房型视觉中心漂移。")
    room_blocks = re.findall(r'<p[^>]*class="[^"]*room-text[^"]*"[^>]*>(.*?)</p>', html, re.DOTALL | re.IGNORECASE)
    if any("<span" in block.lower() for block in room_blocks):
        if not room_span_rule or not css_has(room_span_rule, "display", r"block") or not css_has(room_span_rule, "white-space", r"nowrap"):
            violations.append("❌ Layout A 房型分行必须使用 `.room-text > span{display:block;white-space:nowrap}`，禁止名称内部换行。")
        for block in room_blocks:
            for span_html in re.findall(r"<span[^>]*>(.*?)</span>", block, re.DOTALL | re.IGNORECASE):
                span_text = re.sub(r"<[^>]+>", "", span_html).strip().rstrip("、/ ")
                if "、" in span_text or "/" in span_text:
                    violations.append("❌ Layout A 每个 `.room-text > span` 只能承载一个完整房型；只允许在房型之间换行。")
                    break
    return violations


def validate_package_layout_g(html: str, css: str) -> list[str]:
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


def validate_package_layout_h(html: str, css: str) -> list[str]:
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


def validate_package_layout_i(html: str, css: str) -> list[str]:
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
    if room_rule and not re.search(r"padding\s*:\s*12px\s+8px", room_rule):
        violations.append("❌ Layout I 房型列内边距必须保持 `12px 8px`。")
    return violations


def validate_package_layout_i_destination(html: str, css: str) -> list[str]:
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


def validate_package_layout_l(html: str, css: str) -> list[str]:
    if "single-price-roomlist" not in html and "single-price-roomlist" not in css:
        return []

    violations: list[str] = []
    is_oriental = bool(re.search(r'data-style-variant=["\']oriental["\']', html, re.IGNORECASE))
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
    semicolon_lines_rule = css_rule(css, ".rule__value.rule__value--semicolon-lines")

    if wrap_rule:
        if not css_has_px(wrap_rule, "width", 710) or not css_has_px(wrap_rule, "height", 155):
            violations.append("❌ Layout L 主体必须是 `width:710px;height:155px`，与完整海报内容区同宽。")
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
            violations.append("❌ Layout L room list 区必须用 flex 垂直居中，避免右侧文案溢出。")
    if rooms_text_rule:
        if not re.search(r"font\s*:\s*500\s+28px/42px", rooms_text_rule):
            violations.append("❌ Layout L room text 必须使用 `PingFang SC Medium 500 28px/42px`。")
        if not css_has(rooms_text_rule, "text-align", r"left"):
            violations.append("❌ Layout L 右侧房型清单默认左对齐。")
        if not re.search(r"(?:max-)?width\s*:\s*464px", rooms_text_rule):
            violations.append("❌ Layout L 右侧房型清单宽度必须收在 `464px` 内。")
    if combined_rule:
        if notice_bottom_padding_px(combined_rule) != 34:
            violations.append("❌ Layout L `.combined-block` 必须保留 `padding-bottom:34px`，显示权益/规则后的底部呼吸。")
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
    if "赠送免费房券使用规则" in html and html.count("；") >= 2:
        if not semicolon_lines_rule or not css_has(semicolon_lines_rule, "display", r"flex") or not css_has(semicolon_lines_rule, "flex-direction", r"column"):
            violations.append("❌ Layout L 分号分隔的长房券规则必须用 `.rule__value--semicolon-lines` 纵向逐句排列。")
        rule_match = re.search(
            r'<span[^>]*class="[^"]*\brule__value--semicolon-lines\b[^"]*"[^>]*>([\s\S]*?)</span>\s*</div>',
            html,
            re.IGNORECASE,
        )
        if not rule_match:
            violations.append("❌ Layout L 长房券规则缺 `.rule__value--semicolon-lines` 内容容器。")
        else:
            line_texts = [
                re.sub(r"<[^>]+>", "", item).strip()
                for item in re.findall(r'<span[^>]*class="[^"]*\brule__line\b[^"]*"[^>]*>([\s\S]*?)</span>', rule_match.group(1), re.IGNORECASE)
            ]
            if len(line_texts) < 2 or any(not text.endswith("；") for text in line_texts):
                violations.append("❌ Layout L 长房券规则必须按每个 `；` 分句换行，且每一行保留结尾分号。")
    if re.search(r"\.single-price-roomlist__[^{]*\{[^}]*border-(?:left|right)\s*:", css, re.DOTALL):
        violations.append("❌ Layout L 左价块和右房型之间不能加竖线，只能用 22px gap 分区。")
    l_section = re.search(
        r"<section[^>]*class=\"[^\"]*single-price-roomlist[^\"]*\"[^>]*>([\s\S]*?)</section>",
        html,
        re.IGNORECASE,
    )
    if l_section and any(seg in {"价格", "房型", "价格/房型", "价格｜房型"} for seg in text_segments_from_fragment(l_section.group(1))):
        violations.append("❌ Layout L 主体不应补 `价格/房型` 表头。")
    if l_section:
        fragment = l_section.group(1)
        amount_count = len(re.findall(r"class=\"[^\"]*single-price-roomlist__amount[^\"]*\"", fragment))
        nights_count = len(re.findall(r"class=\"[^\"]*single-price-roomlist__nights[^\"]*\"", fragment))
        if amount_count > 1 or nights_count > 1:
            violations.append("❌ Layout L 只能表达单个共享价格；检测到多个价格档，请回退到 A/J/E/F 等多价格结构。")
    return violations


def validate_package_layout_e(html: str, css: str) -> list[str]:
    is_e = "tier__name-line" in html and "tier-benefits-module" in html
    if not is_e:
        return []

    violations: list[str] = []
    is_oriental = has_oriental_variant(html)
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
    if "benefit__items--grid" in html or re.search(r"\.benefit__items[^{}]*\{[^}]*grid-template-columns\s*:", css, re.IGNORECASE | re.DOTALL):
        violations.append("❌ Layout E 权益内容不得使用双列 grid；所有类别必须单列纵向排列。")
    return violations


def validate_package_layout_f(html: str, css: str) -> list[str]:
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


def validate_hero(path: pathlib.Path, html: str) -> list[str]:
    css = style_blocks(html)
    violations = []
    violations += check_width(html, [790])
    if HEX_BLACK_RE.search(html):
        violations.append("❌ hero 使用了 `#000/#000000` 纯黑。")
    poster_match = re.search(r"\.poster\s*\{[^}]*\}", css)
    if poster_match and "overflow:hidden" not in poster_match.group(0).replace(" ", ""):
        violations.append("❌ `.poster` 缺 `overflow:hidden` 兜底。")
    violations += check_title_wrap(html, ["heading__title", "hotel-name", "shop__name"], module="hero")
    package_segments = text_segments(html)
    cjk_hits = package_spacing_hits(package_segments)
    if cjk_hits:
        violations.append(f"❌ 中文/数字/Latin/｜ 两侧出现多余空格，例如 {cjk_hits[:4]}。")
    middledot_hits: list[str] = []
    for seg in package_segments:
        middledot_hits.extend(MIDDLEDOT_RE.findall(seg))
    if middledot_hits:
        violations.append(f"❌ `·` 两侧出现空格，例如 {middledot_hits[:4]}；必须紧贴原文。")
    return violations


def validate_visible_parentheses(html: str) -> list[str]:
    # aria-hidden only hides text from accessibility APIs, not from the image.
    # Join inline fragments by owner before pairing: '(' and ')' may be spans.
    violations = []
    owners: dict[str | None, list[str]] = {}
    for module, segment in visible_module_text(html, include_aria_hidden=True):
        owners.setdefault(module, []).append(segment)
        if "（" in segment or "）" in segment:
            violations.append(f"❌ 可见文案必须统一使用半角括号 `()`；检测到 `{segment}`。")
    for parts in owners.values():
        segment = ''.join(parts)
        if re.search(r"\(\(|\)\)|（\(|\)）", segment):
            violations.append(f"❌ 可见文案存在重复括号：`{segment}`。")
        depth, invalid_order = 0, False
        for char in segment:
            depth += (char == '(') - (char == ')')
            invalid_order |= depth < 0
        if depth or invalid_order:
            violations.append(f"❌ 可见文案括号未配对：`{segment}`。")
    return violations


def validate_full_poster(path: pathlib.Path, html: str, plan: dict | None = None) -> list[str]:
    css = style_blocks(html)
    violations = validate_visible_parentheses(html)
    layout_owned = False
    if plan is not None:
        # Reuse the registry resolver; never duplicate layout element lists here.
        scripts = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / 'skills/hotel-poster-full-poster/scripts'
        if str(scripts) not in sys.path:
            sys.path.insert(0, str(scripts))
        from poster_asset_harness import registered_hero_layout_id, hero_overlay_contract_errors
        layout_owned = bool(registered_hero_layout_id(plan))
        if layout_owned:
            overlay_errors, _ = hero_overlay_contract_errors(plan, html)
            violations.extend(overlay_errors)
        elif (plan.get('preflight') or {}).get('hero_overlay'):
            violations.append('❌ Hero layout 未登记或 registry 不可用，不能按通用顶部栏规则代替验收。')
    declared_layout = bool(re.search(r'\bdata-hero-layout-id\s*=', re.sub(r'<!--.*?-->', '', html, flags=re.DOTALL)))
    if declared_layout and not layout_owned:
        violations.append('❌ 已声明 Hero layout，但缺少可解析的对应计划；请传入 --plan asset-plan.json。')
    violations += check_width(html, [790])
    if HEX_BLACK_RE.search(html):
        violations.append("❌ full-poster 使用了 `#000/#000000` 纯黑。")
    poster_match = re.search(r"\.poster\s*\{[^}]*\}", css)
    if poster_match and "overflow:hidden" not in poster_match.group(0).replace(" ", ""):
        violations.append("❌ `.poster` 缺 `overflow:hidden` 兜底。")

    hero_section_match = re.search(
        r"<section[^>]*class=\"[^\"]*\bhero\b[^\"]*\"[^>]*>(.*?)</section>",
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    hero_blob = hero_section_match.group(1) if hero_section_match else ""
    hero_css_refs = re.findall(r"\.hero[^{]*\{[^}]*\}", css, flags=re.DOTALL | re.IGNORECASE)
    hero_looks_replaced = bool(
        not layout_owned and not declared_layout and hero_blob
        and (
            re.search(r"<img\b", hero_blob, re.IGNORECASE)
            or re.search(r"background(?:-image)?\s*:\s*[^;{}]*url\(", "\n".join(hero_css_refs), re.IGNORECASE)
            or re.search(r"hero-(?:image|generated|photo|bg)", hero_blob + css, re.IGNORECASE)
        )
    )
    has_topbar = not layout_owned and not declared_layout and all(token in html for token in ("hero__top", "hero__logo", "hero__addr"))
    has_topbar_skip = re.search(r"NO-HERO-TOPBAR|no hero topbar|skip hero topbar", html, re.IGNORECASE)
    if hero_looks_replaced and not has_topbar and not has_topbar_skip:
        violations.append("❌ hero 已接入成图但缺 topbar；需叠加 `.hero__top` / `.hero__logo` / `.hero__addr`，或用 `NO-HERO-TOPBAR` 注释明确跳过。")
    if hero_looks_replaced and has_topbar and not re.search(r"hero-topbar-pig-logo|xiaozhu-logo|assets/img/logo\.png|alt=[\"']小猪民宿[\"']", html, re.IGNORECASE):
        violations.append("❌ hero topbar 的 logo 不是规范小猪民宿标识；必须复用 `hero-topbar-pig-logo.html`，禁止用酒店字标/项目名文字代替。")
    if has_topbar and not re.search(r"TOPBAR-ADDR-SIZE-OVERRIDE", html, re.IGNORECASE):
        addr_rule = css_rule(css, ".hero__addr")
        addr_font_ok = bool(
            re.search(r"font\s*:\s*400\s+28px/1[^;]*PingFang SC", addr_rule, re.IGNORECASE)
            or (
                css_has_px(addr_rule, "font-size", 28)
                and css_has(addr_rule, "font-weight", r"400|normal")
                and css_has(addr_rule, "line-height", r"1(?:\.0+)?(?:\b|;)")
                and re.search(r"font-family\s*:[^;]*PingFang SC", addr_rule, re.IGNORECASE)
            )
        )
        if not addr_font_ok:
            violations.append("❌ `.hero__addr` 必须使用 `PingFang SC Regular 28px/1`，与小猪民宿 wordmark 的可见字高接近。")
    if has_topbar:
        contrast = re.search(r"TOPBAR-CONTRAST\s*:\s*(pass|needs-scrim)", html, re.IGNORECASE)
        if not contrast:
            violations.append("❌ hero topbar 缺 `TOPBAR-CONTRAST: pass|needs-scrim` 审查标记；必须记录右上角局部对比结论。")
        elif contrast.group(1).lower() == "needs-scrim":
            hero_tag = hero_section_match.group(0) if hero_section_match else ""
            scrim_rule = css_rule(css, ".hero--topbar-scrim::before")
            if "hero--topbar-scrim" not in hero_tag or not re.search(r"background\s*:\s*linear-gradient", scrim_rule, re.IGNORECASE):
                violations.append("❌ topbar 对比不足时必须给 hero 加 `.hero--topbar-scrim`，并提供同主标题色相的渐隐遮罩。")
            if "--hero-title-color" not in hero_tag:
                violations.append("❌ `.hero--topbar-scrim` 必须在 hero 上声明 `--hero-title-color`，遮罩不得另起无关色相。")

    module_spacing_targets = [
        ("package-section", "Hero→Package / Package 模块入口"),
        ("public-section", "Package→公区 / 公区模块入口"),
        ("rooms-section", "公区→Rooms / Rooms 模块入口"),
        ("notice-section", "Rooms→Notice / Notice 模块入口"),
    ]
    modern_style = bool(re.search(r'data-style-variant=[\"\']modern[\"\']', html))
    for class_name, label in ([] if modern_style else module_spacing_targets):
        if not has_full_module_padding_top_100(html, css, class_name):
            violations.append(f"❌ full-poster `{class_name}` 未检测到 100px 顶部模块间距；{label} 应由该模块入口 padding-top 承载。")
    if not has_notice_bottom_padding_min(html, css):
        violations.append("❌ full-poster `notice-section` 底部收尾间距不足；Notice 末 → 海报底不得小于 80px，允许有记录的更大用户覆盖。")

    has_z1 = has_class(html, "z1") or has_class(html, "zone1")
    has_z2 = has_zone2_content(html)
    if has_z2 and not has_zone2_module_title(html):
        violations.append("❌ full-poster 检测到 zone2/设施内容但缺 zone2 板块标题；完整海报中 zone2 不能裸露设施图。")
    if has_z1 and has_z2 and not re.search(r'data-style-variant=[\"\']modern[\"\']', html) and not has_zone1_zone2_spacing_100(html, css):
        violations.append("❌ full-poster 中 zone1→zone2 未检测到 100px 子区切换间距；推荐由 `.z2{padding-top:100px}` 承载。")

    package_segments = text_segments(html)
    cjk_hits = package_spacing_hits(package_segments)
    if cjk_hits:
        violations.append(f"❌ 中文/数字/Latin/｜ 两侧出现多余空格，例如 {cjk_hits[:4]}。")
    middledot_hits: list[str] = []
    for seg in package_segments:
        middledot_hits.extend(MIDDLEDOT_RE.findall(seg))
    if middledot_hits:
        violations.append(f"❌ `·` 两侧出现空格，例如 {middledot_hits[:4]}；必须紧贴原文。")
    return violations


def validate_package(path: pathlib.Path, html: str) -> list[str]:
    css = style_blocks(html)
    html_without_comments = re.sub(r"<!--.*?-->", "", html, flags=re.DOTALL)
    package_segments = text_segments(html)
    violations = []
    is_layout_e = "tier__name-line" in html and "tier-benefits-module" in html
    violations += check_width(html, [710, 730, 750, 790])
    if HEX_BLACK_RE.search(html):
        violations.append("❌ package 使用了 `#000/#000000` 纯黑。")
    if re.findall(r"border[\w-]*\s*:\s*[^;{}]*\b(dashed|dotted)\b", css):
        violations.append("❌ package 用了 dashed/dotted 线；只能用 solid。")
    violations += check_title_wrap(html, ["section-title", "compact-card__title", "room__name"], module="package")
    cjk_hits = package_spacing_hits(package_segments)
    if cjk_hits:
        violations.append(f"❌ 中文/数字/Latin/｜ 两侧出现多余空格，例如 {cjk_hits[:4]}。")
    middledot_hits: list[str] = []
    for seg in package_segments:
        middledot_hits.extend(MIDDLEDOT_RE.findall(seg))
    if middledot_hits:
        violations.append(f"❌ `·` 两侧出现空格，例如 {middledot_hits[:4]}；必须紧贴原文。")
    if re.search(r"[●•]\s*(有效使用日期|使用日期|加价政策|使用政策|退改规则|入住规则)", html_without_comments):
        violations.append("❌ package rules 文案前带 `●/•`；rules 起头必须去掉 bullet。")
    if re.search(r"\d+\s*元起\s*\d+\s*晚", html_without_comments) or re.search(r"\d+\s*元起\s*\d+\s*天\s*\d+\s*晚", html_without_comments):
        violations.append("❌ package 价格顺序异常；必须统一整理为 `N天M晚1234元起` / `N晚1234元起`。")
    price_fragments = re.findall(
        r'<(?:div|section|span)[^>]*class="[^"]*(?:price|amount)[^"]*"[^>]*>[\s\S]{0,800}?</(?:div|section|span)>',
        html_without_comments,
        re.IGNORECASE,
    )
    price_text = " ".join(
        re.sub(r"<[^>]+>", "", fragment)
        for fragment in price_fragments
    )
    if re.search(r"\d+\s*晚\s*连住", price_text) or re.search(r"元起\s*\d+\s*晚\s*连住", price_text):
        violations.append("❌ package 价格文案含“连住”；价格结构里只保留核心晚数。")
    wireframe_path = path.parent / "wireframe.json"
    if wireframe_path.is_file():
        try:
            wireframe = json.loads(wireframe_path.read_text(encoding="utf-8"))
            package_data = wireframe.get("modules", {}).get("package", {}) or wireframe.get("package", {})
            expected_tags = [
                str(tag.get("tag", "")).strip()
                for block in package_data.get("benefit_blocks", [])
                for tag in block.get("tags", [])
                if str(tag.get("tag", "")).strip()
            ]
            if 'data-package-style="oriental"' in html_without_comments:
                # Keep source block boundaries: canonical categories merge
                # only within the same source scope, never across scopes.
                def canonical_benefit_tag(value):
                    return '享' if value in {'游', '娱', '礼', '赠', '玩', '行'} else value.replace('⻝', '食')
                expected_tags = []
                for block in package_data.get('benefit_blocks', []):
                    scoped = [canonical_benefit_tag(str(t.get('tag', '')).strip()) for t in block.get('tags', []) if str(t.get('tag', '')).strip()]
                    expected_tags.extend(dict.fromkeys(scoped))
                rendered_tags = [canonical_benefit_tag(re.sub(r'<[^>]+>', '', t).strip()) for t in re.findall(
                    r'<span[^>]*class="[^"]*\boriental-benefit__label\b[^"]*"[^>]*>(.*?)</span>',
                    html_without_comments, re.S)]
            else:
                rendered_tags = None
            rendered_tags = rendered_tags if rendered_tags is not None else [
                re.sub(r"^[\[【(（]\s*|\s*[\]】)）]$", "", text).strip()
                for text in re.findall(
                    r'<span[^>]*class="[^"]*\bbenefit__tag\b[^"]*"[^>]*>([^<]+)</span>',
                    html_without_comments,
                    re.IGNORECASE,
                )
            ]
            if expected_tags and rendered_tags[:len(expected_tags)] != expected_tags:
                violations.append(f"❌ package 权益标签未逐字沿用 wireframe：期望 {expected_tags}，实际 {rendered_tags[:len(expected_tags)]}。")
        except (json.JSONDecodeError, OSError):
            violations.append("❌ package 无法读取同目录 wireframe.json，不能校验权益标签原文。")
    if re.search(r"\.combined-block\s*\{[^}]*border-top\s*:", css):
        violations.append("❌ `.combined-block` 顶部出现隔断线；price/room 与权益之间不能加线。")
    if re.search(r"\.pkg-block__price-col\s*\+\s*\.pkg-block__price-col\s*\{[^}]*border-(?:left|right)\s*:", css, re.DOTALL):
        violations.append("❌ 独立价格 block 内部不应使用中线区分价格档；多个价格档只能用等分、gap、padding、留白区分。")
    benefit_selectors = [".benefit-list"] if is_layout_e else [".benefits", ".benefit", ".benefit-list"]
    for selector in benefit_selectors:
        if re.search(rf"{re.escape(selector)}\s*\{{[^}}]*border-top\s*:", css):
            violations.append(f"❌ `{selector}` 出现顶部隔断线；权益块顶部不应加线。")
        if re.search(rf"{re.escape(selector)}\s*\{{[^}}]*border-bottom\s*:", css):
            violations.append(f"❌ `{selector}` 出现底部隔断线；隔断线应只放在 benefits → rules 之间的独立 divider。")

    if is_layout_e:
        is_oriental_e = has_oriental_variant(html_without_comments)
        if "shared-benefit-block" in html_without_comments:
            violations.append("❌ Layout E 不应用 `shared-benefit-block` 重组权益/规则；必须保留 E asset 的 `.benefits` + 透明 `.tier-rules`。")
        e_benefits_rule = css_rule(css, ".benefits")
        if e_benefits_rule and re.search(r"border-(?:top|bottom)\s*:", e_benefits_rule, re.IGNORECASE):
            violations.append("❌ Layout E 的 tier block → 权益只留间距；`.benefits` 不应有顶部/底部外隔断线。")
        if e_benefits_rule and not re.search(r"background\s*:\s*linear-gradient\(", e_benefits_rule, re.IGNORECASE):
            violations.append("❌ Layout E 的 `.benefits` 必须使用同主题低饱和渐变填充。")
        if e_benefits_rule and not re.search(r"linear-gradient\([^;{}]*var\(--tier-body-bg\)", e_benefits_rule, re.IGNORECASE):
            violations.append("❌ Layout E 权益渐变的最重色必须复用 `var(--tier-body-bg)`，与 Package block 填充色完全一致。")
        tier_body_rule = css_rule(css, ".tier__body")
        if tier_body_rule and not re.search(r"background\s*:\s*var\(--tier-body-bg\)", tier_body_rule, re.IGNORECASE):
            violations.append("❌ Layout E 的 `.tier__body` 必须使用 `var(--tier-body-bg)`，供权益渐变复用同色起点。")
        e_tag_rule = css_exact_rule(css, ".benefit__tag")
        if e_tag_rule:
            if is_oriental_e:
                if not re.search(r"font\s*:\s*400\s+30px", e_tag_rule, re.IGNORECASE):
                    violations.append("❌ 东方 Layout E 的 `.benefit__tag` 必须使用 Sky Heart 400/30px。")
            else:
                if not re.search(r"(?:font\s*:[^;]*|font-size\s*:\s*)32px", e_tag_rule, re.IGNORECASE):
                    violations.append("❌ Layout E 的 `.benefit__tag` 必须为32px，比权益正文高一档。")
                if not re.search(r"(?:font\s*:\s*(?:500|600|700|800|900)|font-weight\s*:\s*(?:500|600|700|800|900|semibold|bold))", e_tag_rule, re.IGNORECASE):
                    violations.append("❌ Layout E 的 `.benefit__tag` 必须使用 SemiBold/Bold 字重。")
        if "shared-rules" in html_without_comments:
            if "tier-rules" not in html_without_comments:
                violations.append("❌ Layout E 的使用规则必须放在透明 `.tier-rules` 中，不使用其他背景承载块。")
            tier_rules_rule = css_rule(css, ".tier-rules")
            if tier_rules_rule:
                background_match = re.search(r"background(?:-color)?\s*:\s*([^;}]+)", tier_rules_rule, re.IGNORECASE)
                if background_match and background_match.group(1).strip().lower() not in {"transparent", "none"}:
                    violations.append("❌ Layout E 的 `.tier-rules` 不允许背景填充；必须为 `transparent` 或不声明 background。")
        if "tier-benefits-module" not in html_without_comments or "shared-rules" not in html_without_comments:
            violations.append("❌ Layout E 的“权益”必须是完整 `.tier-benefits-module`，同时包含 `.benefits` 权益内容和 `.shared-rules` 使用规则。")
        if is_oriental_e:
            if not (
                re.search(r"\.tier-rules::before\s*\{[^}]*height\s*:\s*1px[^}]*background\s*:\s*var\(--oriental-line\)", css, re.IGNORECASE | re.DOTALL)
                and re.search(r"\.tier-rules::after\s*\{[^}]*width\s*:\s*5px[^}]*height\s*:\s*5px[^}]*box-shadow\s*:\s*705px\s+0", css, re.IGNORECASE | re.DOTALL)
            ):
                violations.append("❌ 东方 Layout E 权益→规则隔断必须使用710px点线结构。")
        elif not re.search(r"\.tier-rules::before\s*\{[^}]*left\s*:\s*24px[^}]*right\s*:\s*24px", css, re.IGNORECASE | re.DOTALL):
            violations.append("❌ Layout E 的权益→规则隔断线必须左右各缩进24px，与类别隔断线保持相同内容宽度。")
        if not re.search(r"linear-gradient\([^;{}]*var\(--tier-body-bg\)[^;{}]*var\(--tier-body-bg\)\s*72%[^;{}]*rgba\([^)]*,\s*0\)\s*100%", css, re.IGNORECASE | re.DOTALL):
            violations.append("❌ Layout E 权益渐变必须按冻结资产保持 `--tier-body-bg` 实色到72%，再于100%淡出至 alpha 0。")

    is_layout_j = "compact-card" in html and "compact-price" in html
    if is_layout_j and "shared-benefit-block" in html_without_comments and "shared-rules" not in html_without_comments:
        violations.append("❌ Layout J asset 的卡外权益块必须同时包含权益内容和使用规则；不能只示范食/享项。")

    is_layout_n = "pkg-dense-card" in html and "pkg-dense-body" in html
    if has_oriental_variant(html) and not is_layout_n:
        oriental_tags = [match.group("body") for match in re.finditer(
            r'<(?P<tag>span|div)(?P<attrs>[^>]*class=["\'][^"\']*\bbenefit__tag\b[^"\']*["\'][^>]*)>(?P<body>[\s\S]*?)</(?P=tag)>',
            html_without_comments,
            re.IGNORECASE,
        ) if not re.search(r'(?:^|\s)hidden(?:\s|=|$)', match.group("attrs"), re.IGNORECASE)]
        if not oriental_tags:
            violations.append("❌ 非 N 东方 Package 缺少可校验的权益类别 tag。")
        for tag in oriental_tags:
            if not re.search(r'data-benefit-icon="[^"]+"', tag, re.IGNORECASE):
                label = re.sub(r"<[^>]+>", "", tag).strip()
                violations.append(f"❌ 非 N 东方 Package 权益类别 `{label}` 缺少同一 tag 内的语义图标 `data-benefit-icon`。")
        food_tags = [tag for tag in oriental_tags if re.sub(r"<[^>]+>", "", tag).strip().startswith("食")]
        for tag in food_tags:
            if not re.search(r'data-benefit-icon="food"', tag, re.IGNORECASE):
                violations.append("❌ 东方 Package `食` 类别必须使用 `data-benefit-icon=\"food\"`。")
        play_tags = [tag for tag in oriental_tags if re.sub(r"<[^>]+>", "", tag).strip().startswith("玩")]
        for tag in play_tags:
            if not re.search(r'data-benefit-icon="play"', tag, re.IGNORECASE):
                violations.append("❌ 东方 Package `玩` 类别必须使用 `data-benefit-icon=\"play\"`。")
        drink_tags = [tag for tag in oriental_tags if re.sub(r"<[^>]+>", "", tag).strip().startswith("饮")]
        for tag in drink_tags:
            if not re.search(r'data-benefit-icon="drink"', tag, re.IGNORECASE):
                violations.append("❌ 东方 Package `饮` 类别必须使用 `data-benefit-icon=\"drink\"`。")
        if len(oriental_tags) > 1 and not re.search(
            r"(?:oriental-benefit|benefit)\s*\+\s*\.(?:oriental-benefit|benefit)::before\s*\{[^}]*\bwidth\s*:\s*630px",
            css,
            re.IGNORECASE | re.DOTALL,
        ):
            violations.append("❌ 东方 Package 权益类别间浅色隔断线必须为630px并水平居中，禁止550px短线。")
        if re.search(r"\[data-benefit-icon[^{}]*\{[^}]*\b(?:background|color)\s*:\s*currentColor", css, re.IGNORECASE | re.DOTALL):
            if not re.search(r"\[data-benefit-icon\][^{]*\{[^}]*color\s*:\s*(?:var\(--oriental-line\)|#946d59)", css, re.IGNORECASE | re.DOTALL):
                violations.append("❌ 东方 Package 权益 icon 最终颜色必须为 `--oriental-line/#946D59`，不得继承深墨色。")
        if "tier-rules" in html_without_comments:
            has_canonical_divider = "oriental-rules-divider" in html_without_comments
            has_e_dot_line = bool(
                re.search(r"tier-rules::before\s*\{[^}]*height\s*:\s*1px[^}]*background\s*:\s*var\(--oriental-line\)", css, re.IGNORECASE | re.DOTALL)
                and re.search(r"tier-rules::after\s*\{[^}]*width\s*:\s*5px[^}]*height\s*:\s*5px[^}]*border-radius\s*:\s*50%[^}]*box-shadow\s*:\s*705px\s+0", css, re.IGNORECASE | re.DOTALL)
            )
            if not (has_canonical_divider or has_e_dot_line):
                violations.append("❌ 东方 Package 权益→规则深色隔断必须使用710px点线结构：两端5px圆点 + 中间1px线。")
    if is_layout_n:
        required_n_tokens = (
            "pkg-dense-price-title",
            "pkg-dense-head",
            "pkg-dense-left",
            "pkg-dense-right",
            "pkg-dense-store",
            "pkg-dense-benefits",
        )
        missing_n_tokens = [token for token in required_n_tokens if token not in html_without_comments]
        if missing_n_tokens:
            violations.append(f"❌ Layout N 缺少核心结构 token：{', '.join(missing_n_tokens)}。")
        dense_card_rule = css_rule(css, ".pkg-dense-card")
        if not dense_card_rule or not re.search(r"width\s*:\s*730px", dense_card_rule, re.IGNORECASE):
            violations.append("❌ Layout N `.pkg-dense-card` 必须保持730px宽度。")
        for selector in (".pkg-dense-head", ".pkg-dense-body"):
            dense_grid_rule = css_exact_rule(css, selector)
            if not dense_grid_rule or not re.search(r"grid-template-columns\s*:\s*370px\s+360px", dense_grid_rule, re.IGNORECASE):
                violations.append(f"❌ Layout N `{selector}` 必须使用370px 360px同列网格。")
        dense_right_rule = css_rule(css, ".pkg-dense-right")
        if not dense_right_rule or not re.search(r"border-left\s*:", dense_right_rule, re.IGNORECASE):
            violations.append("❌ Layout N 右侧权益列必须保留贯通的左分隔线。")
        dense_summary_rule = css_rule(css, ".pkg-dense-price-text .summary")
        if dense_summary_rule:
            summary_size = re.search(r"font-size\s*:\s*([^;}]+)", dense_summary_rule, re.IGNORECASE)
            if summary_size and summary_size.group(1).strip().lower() != "inherit":
                violations.append("❌ Layout N 价格摘要中的 summary 必须与晚数价格同字号；使用 `font-size:inherit` 或不单独声明字号。")
        dense_price_rule = css_rule(css, ".pkg-dense-price-text")
        if not dense_price_rule or not re.search(r"gap\s*:\s*24px", dense_price_rule, re.IGNORECASE):
            violations.append("❌ Layout N 价格组与后续亮点之间必须使用 `gap:24px`。")
        dense_tiers_rule = css_rule(css, ".pkg-dense-price-tiers")
        if not dense_tiers_rule or not re.search(r"gap\s*:\s*18px", dense_tiers_rule, re.IGNORECASE):
            violations.append("❌ Layout N 相邻价格档必须维持 `gap:18px`。")
        dense_marker = html.find('class="pkg-dense-section')
        if dense_marker >= 0:
            dense_open = html.rfind("<", 0, dense_marker)
            dense_scope_start = html.rfind("<section", 0, dense_open)
            if dense_scope_start < 0:
                dense_scope_start = html.rfind("<main", 0, dense_open)
            dense_prefix = html[max(dense_scope_start, 0):dense_open]
            if "section-title" in dense_prefix or re.search(r"套餐详情|PACKAGE\s+DETAILS", dense_prefix, re.IGNORECASE):
                violations.append("❌ Layout N 不显示 Package 模块标题；删除 `套餐详情`、`PACKAGE DETAILS` 和 `.section-title`，直接从价格摘要开始。")
        has_dense_benefits = "pkg-dense-benefit" in html_without_comments
        has_dense_rules = "pkg-dense-rules" in html_without_comments
        has_no_rules_scope = bool(re.search(r"RULES-SCOPE\s*:\s*none", html, re.IGNORECASE))
        if has_dense_benefits and not has_dense_rules and not has_no_rules_scope:
            violations.append("❌ Layout N 的权益模块必须包含 `.pkg-dense-rules`；PDF明确无使用政策时需写 `RULES-SCOPE:none` 注释。")

    pkg_block_count = len(re.findall(r'class="[^"]*(?:^|\s)pkg-block(?:\s|$)[^"]*"', html))
    internal_benefits_count = len(re.findall(r'class="[^"]*(?:^|\s)pkg-block__benefits(?:\s|$)[^"]*"', html))
    external_benefits_count = len(re.findall(r'class="[^"]*(?:^|\s)(?:combined-block|pkg-benefits)(?:\s|$)[^"]*"', html))
    has_benefit_markup = bool(re.search(r'class="[^"]*(?:benefits|benefit|benefit__items|benefit__tag)[^"]*"', html))
    has_rules_markup = bool(re.search(r'class="[^"]*(?:pkg__divider|rules|rule__key|rule__value)[^"]*"', html))
    if has_benefit_markup or has_rules_markup:
        if "ASSET-SOURCE:" not in html:
            violations.append("❌ package 出现权益/规则结构，但缺 `ASSET-SOURCE:` 注释；必须标明作为结构基底的 asset 文件，禁止无来源自造结构。")
        elif not re.search(r"ASSET-SOURCE:[\s\S]*?reused:", html) or not re.search(r"ASSET-SOURCE:[\s\S]*?adapted:", html):
            violations.append("❌ package `ASSET-SOURCE` 必须同时写明 `reused:` 和 `adapted:`；允许适配数量/内容/主题色，但要可追溯。")

    if pkg_block_count >= 2 and internal_benefits_count > 0 and external_benefits_count > 0:
        violations.append("❌ 同一 package 同时出现 block 内权益和 block 外共享权益；先判断权益是独立还是共享，不要两套结构混用。")
    if pkg_block_count >= 2 and external_benefits_count > 0 and internal_benefits_count == pkg_block_count and pkg_block_count > 0:
        violations.append("❌ 已经存在共享权益承载区时，不要再给每个 price block 都挂一套完整权益。")

    violations += validate_package_layout_a(html, css)
    violations += validate_package_layout_j(html, css)
    violations += validate_package_layout_g(html, css)
    violations += validate_package_layout_h(html, css)
    violations += validate_package_layout_i(html, css)
    violations += validate_package_layout_i_destination(html, css)
    violations += validate_package_layout_l(html, css)
    violations += validate_package_layout_e(html, css)
    violations += validate_package_layout_f(html, css)
    violations += validate_package_paren_notes(html, css)
    violations += validate_package_shared_rules(html, css)
    package_a_shared = bool("package-A-yuemushan.html" in html and re.search(r'class="[^"]*\bcombined-block\b[^"]*"', html))
    package_state = re.search(r'<section(?=[^>]*class="[^"]*\bcombined-block\b[^"]*")(?=[^>]*data-package-state="(breathing|edge)")[^>]*>', html, re.IGNORECASE)
    if package_a_shared and not package_state:
        violations.append("❌ package-A 共享权益结构必须声明 `data-package-state=\"breathing|edge\"`；默认不得静默回退到历史贴边样式。")
    if package_state and package_state.group(1).lower() == "edge" and not re.search(r"PACKAGE-A-EDGE-OVERRIDE", html, re.IGNORECASE):
        violations.append("❌ package-A 使用 `edge` 必须有 `PACKAGE-A-EDGE-OVERRIDE` 注释，记录用户或线框的贴边理由。")
    breathing_used = bool(package_state and package_state.group(1).lower() == "breathing")
    breathing_rule = css_rule(css, ".combined-block--breathing")
    rules_rule = css_rule(css, ".rules")
    if breathing_used:
        if not re.search(r"padding-bottom\s*:\s*34px", breathing_rule, re.IGNORECASE):
            violations.append("❌ `.combined-block--breathing` 必须在联合容器自身提供 `padding-bottom:34px`。")
        if not re.search(r"bottom\s*/\s*100%\s+240px\s+no-repeat", breathing_rule, re.IGNORECASE):
            violations.append("❌ `.combined-block--breathing` 必须使用锚定容器底部的固定 240px 渐变尾部。")
        if not re.search(r"top\s*/\s*100%\s+calc\(\s*100%\s*-\s*240px\s*\)\s+no-repeat", breathing_rule, re.IGNORECASE):
            violations.append("❌ `.combined-block--breathing` 的实色支撑层必须只覆盖尾部渐变上方区域，不能覆盖固定 240px 渐变尾部。")
        background_match = re.search(r"(?:^|;)\s*background\s*:\s*(.+?)(?:;|$)", breathing_rule, re.IGNORECASE | re.DOTALL)
        if background_match and re.search(
            r",\s*(?:#[0-9a-f]{3,8}|rgba?\([^)]*\)|hsla?\([^)]*\)|var\([^)]*\)|[a-z][\w-]*)\s*$",
            background_match.group(1).strip(),
            re.IGNORECASE,
        ):
            violations.append("❌ `.combined-block--breathing` 禁止在渐变层后追加整块不透明纯色 fallback；透明尾部必须直接透出 posterGround。")
        if re.search(r"padding-bottom\s*:\s*(?!0(?:px)?\b)[^;]+", rules_rule, re.IGNORECASE):
            violations.append("❌ 启用 `.combined-block--breathing` 时不得把底部留白塞进 `.rules`；`.rules` 的 padding-bottom 必须为 0。")
        if not re.search(r'class="[^"]*\bcombined-block--breathing\b[^"]*"', html):
            violations.append("❌ package-A 声明 `breathing` 时必须使用 `.combined-block--breathing`。")
    if ATOMIC_PACKAGE_VALIDATOR.is_file():
        spec = importlib.util.spec_from_file_location("hotel_poster_atomic_package_validator", ATOMIC_PACKAGE_VALIDATOR)
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            for violation in module.validate(path):
                if violation not in violations:
                    violations.append(violation)
        else:
            violations.append("❌ 无法加载 package 原子校验器；统一校验入口必须 fail closed。")
    else:
        violations.append(f"❌ package 原子校验器缺失：{ATOMIC_PACKAGE_VALIDATOR}")
    return violations


def validate_zone1(path: pathlib.Path, html: str) -> list[str]:
    css = style_blocks(html)
    for href in re.findall(r'<link[^>]+rel=["\']stylesheet["\'][^>]+href=["\']([^"\']+)["\']', html, re.IGNORECASE):
        linked = (path.parent / href).resolve()
        if linked.is_file():
            css += "\n" + linked.read_text(encoding="utf-8")
    violations = []
    if re.search(r'<meta[^>]+name=["\']asset-role["\'][^>]+content=["\']catalog-only["\']', html, re.IGNORECASE):
        return ["❌ zone1 catalog-only asset is not selectable；总览页只能浏览，不能作为可冻结的成品 asset。"]
    numbered = [
        text for module, text in visible_module_text(html)
        if module == "zone1" and re.match(r"^(?:\d+[.、]|\(\d+\))\s*", text)
    ]
    if numbered:
        violations.append(f"❌ zone1 可见正文不得保留线框结构序号，例如 {numbered[:3]}。")
    violations += check_width(html, [710, 790])
    if HEX_BLACK_RE.search(html):
        violations.append("❌ zone1 使用了 `#000/#000000` 纯黑。")
    violations += check_title_wrap(html, ["heading__title", "hotel-name", "shop__name"], module="zone1")
    violations += check_common_text_spacing(text_segments(html))
    if has_oriental_variant(html):
        default_openers = re.findall(
            r'<header[^>]*class="[^"]*\bexchange-heading\b[^"]*"[^>]*>',
            html,
            re.IGNORECASE,
        )
        if any('data-oriental-zone1="true"' not in opener.lower() for opener in default_openers):
            violations.append("❌ 东方通兑每个 Zone1 分组都必须显式完成东方覆盖；默认 `.exchange-heading` 不得无 `data-oriental-zone1=\"true\"` 残留。")
    title_rule = css_rule(css, ".sec-center .title")
    body_rule = css_rule(css, ".sec-center .body")
    overlap_title_rule = css_rule(css, ".z1__overlap .text-block .sec-title")
    overlap_body_rule = css_rule(css, ".z1__overlap .text-block .body")
    z1_title_rule = css_rule(css, ".z1-title")
    z1_body_rule = css_rule(css, ".z1-body")
    lead_quote_rule = css_rule(css, ".lead__quote")
    for selector, rule in [
        (".sec-center .title", title_rule),
        (".z1__overlap .text-block .sec-title", overlap_title_rule),
    ]:
        if not rule:
            continue
        uses_legacy_songti = bool(re.search(r"font\s*:\s*500\s+32px", rule))
        uses_fliggy_title = bool(
            re.search(r"font\s*:\s*(?:500|600|700)\s+32px", rule)
            and re.search(r"(?:Fliggy|--title-font|var\(--title-font\))", rule, re.IGNORECASE)
        )
        if not (uses_legacy_songti or uses_fliggy_title):
            violations.append(f"❌ zone1 `{selector}` 必须使用 32px 标题字体（Songti legacy 或 Fliggy title-font）。")
        if not css_has(rule, "white-space", r"nowrap"):
            violations.append(f"❌ zone1 `{selector}` 必须 `white-space:nowrap`；放不下先缩字号，不直接换行。")

    body_typography_selectors = [
        ".sec-center .body",
        ".body-center-540",
        ".grp .right .body",
        ".grp-mirror .left .body",
        ".z1__overlap .text-block .body",
        ".z1-body",
    ]
    if "zone1" in path.name.lower():
        body_typography_selectors.append(".body")
    oriental_poster = bool(re.search(r'data-style-variant=["\']oriental["\']', html, re.IGNORECASE))
    for selector in body_typography_selectors:
        rule = css_rule(css, selector)
        if not rule:
            continue
        shorthand_ok = bool(re.search(r"font\s*:\s*400\s+24px/1\.6[^;]*PingFang SC", rule, re.IGNORECASE))
        oriental_shorthand_ok = bool(
            oriental_poster
            and re.search(r"font\s*:\s*400\s+24px/1\.6[^;]*(?:Sky Heart|Sky_Heart)", rule, re.IGNORECASE)
        )
        longhand_ok = bool(
            css_has_px(rule, "font-size", 24)
            and css_has(rule, "font-weight", r"400|normal")
            and css_has(rule, "line-height", r"1\.6(?:\b|;)")
            and re.search(
                r"font-family\s*:[^;]*(?:PingFang SC|Sky Heart|Sky_Heart)" if oriental_poster
                else r"font-family\s*:[^;]*PingFang SC",
                rule,
                re.IGNORECASE,
            )
        )
        if not (shorthand_ok or oriental_shorthand_ok or longhand_ok):
            expected = "东方正文 Sky Heart Regular 24px/1.6" if oriental_poster else "PingFang SC Regular 24px/1.6"
            violations.append(f"❌ zone1 `{selector}` 必须使用 `{expected}`（400），禁止回退到 Light 300。")

    if lead_quote_rule:
        if not css_has(lead_quote_rule, "white-space", r"nowrap"):
            violations.append("❌ zone1 `.lead__quote` 必须优先 `white-space:nowrap`；放不下先缩字号。")

    for title_selector, title_css, body_selector, body_css in [
        (".sec-center .title", title_rule, ".sec-center .body", body_rule),
        (".z1__overlap .text-block .sec-title", overlap_title_rule, ".z1__overlap .text-block .body", overlap_body_rule),
        (".z1-title", z1_title_rule, ".z1-body", z1_body_rule),
    ]:
        title_color = css_color_value(title_css)
        body_color = css_color_value(body_css)
        if title_color and body_color and title_color != body_color:
            violations.append(f"❌ zone1 `{title_selector}` 与 `{body_selector}` 颜色不一致；zone1 section 标题和文案必须使用同一个 heading 色。")

    if ".grp" in css and not re.search(r"\.grp\s+\.left\s+img\s*\{[^}]*position\s*:\s*absolute", css):
        violations.append("❌ Group 左右并排缺 `.grp .left img{position:absolute}`，竖图可能撑坏 row。")
    if ".grp-mirror" in css and not re.search(r"\.grp-mirror\s+\.right\s+img\s*\{[^}]*position\s*:\s*absolute", css):
        violations.append("❌ Group 镜像缺 `.grp-mirror .right img{position:absolute}`，竖图可能撑坏 row。")

    for selector in [".grp .right", ".grp-mirror .left", ".z1-stack"]:
        rule = css_rule(css, selector)
        if not rule:
            continue
        if re.search(r"justify-content\s*:\s*space-between|margin-top\s*:\s*auto", rule, re.IGNORECASE):
            violations.append(f"❌ zone1 `{selector}` 不能用 `space-between/auto` 拉开图文；Group 图文间距应固定 18px 左右，并通过裁剪图片/调整文段宽度实现底线对齐。")
        gap_px = css_numeric_px(rule, "gap")
        if gap_px is not None and gap_px > 24:
            violations.append(f"❌ zone1 `{selector}` 图文 gap 检测到 {gap_px:g}px；Group 内图文 gap 应控制在 16-24px，默认 18px，底线偏差靠图片裁剪和文段宽度调整。")

    if re.search(r"\.(?:z1-text-card|text-card)\s+p\s*\{[^}]*margin-top\s*:", css, re.DOTALL):
        has_first_child_reset = re.search(
            r"\.(?:z1-text-card|text-card)\s*(?:>\s*)?p:first-child\s*\{[^}]*margin-top\s*:\s*0",
            css,
            re.DOTALL,
        )
        if not has_first_child_reset:
            violations.append("❌ zone1 无标题纯正文可能叠加首段 margin；检测到 text-card p margin-top，但缺 `p:first-child{margin-top:0}`。")

    section_blocks = extract_element_blocks_by_class(
        html,
        r"(?:\bz1-sec\b|\bfeature\b|\blead\b|\bz1-pair\b|\bz1-single\b)",
        tags=r"div|section|article",
    )
    for block in section_blocks:
        block_text = "".join(re.sub(r"\s+", "", seg) for seg in text_segments_from_fragment(block))
        block_class_match = re.search(r'class="([^"]*)"', block, re.IGNORECASE)
        block_classes = block_class_match.group(1) if block_class_match else ""
        if re.search(r"opener|entry|shop|hotel", block_classes, re.IGNORECASE):
            continue
        if "民宿名称" in block_text or "酒店名称" in block_text or "地址：" in block_text or "地址:" in block_text:
            violations.append("❌ zone1 opener（民宿/酒店名称、地址）被放进 narrative section；opener 只算 title/address block，不计入 zone1 section。")
            break

    layout_sequence: list[str] = []
    for block in section_blocks:
        family = None
        if re.search(r'class="[^"]*grp-mirror[^"]*"', block):
            family = "group-mirror"
        elif re.search(r'class="[^"]*\bgrp\b[^"]*"', block):
            family = "group"
        elif "layout-1t2b" in block:
            family = "layout-1t2b"
        elif "layout-2t1b" in block:
            family = "layout-2t1b"
        elif "layout-5mosaic" in block:
            family = "layout-5mosaic"
        elif "layout-triple" in block:
            family = "layout-triple"
        elif "layout-split3" in block:
            family = "layout-split3"
        elif "z1__overlap" in block:
            family = "overlap"
        elif re.search(r'class="[^"]*lead__main[^"]*"', block):
            family = "single-full"
        if family:
            layout_sequence.append(family)
    for prev, cur in zip(layout_sequence, layout_sequence[1:]):
        if prev == cur:
            violations.append("❌ zone1 相邻 narrative sections 使用了同一种图片 group；若非唯一可行排法，应主动错开节奏。")
            break
    triple_used = "layout-triple" in html
    if triple_used:
        triple_rule = css_rule(css, ".layout-triple")
        if not triple_rule or not css_has_px(triple_rule, "gap", 16):
            violations.append("❌ zone1 triple portrait image gap must be 16px：`.layout-triple` 必须使用 `gap:16px`。")
    if "landscape-plus-triple-portrait" in html:
        composition_rule = css_rule(css, ".photo-composition")
        if not composition_rule or not css_has_px(composition_rule, "gap", 16):
            violations.append("❌ zone1 landscape-plus-triple portrait image gap must be 16px：横图到三竖图必须使用 `gap:16px`。")
    landscape_count = len(re.findall(r'class="[^"]*\blandscape-frame\b[^"]*"', html))
    if triple_used and landscape_count:
        if "layout-5mosaic" in html:
            violations.append("❌ zone1 三竖图＋横图原子组合不能同时混用五图拼贴；二者是不同叙事路由。")
        if landscape_count not in (1, 2):
            violations.append("❌ zone1 三竖图组合只允许 1 或 2 个可选横图原子；不得补位或留空。")
    if re.search(r'data-zone1-style-variant=["\']oriental["\']', html, re.IGNORECASE):
        recipe_count = len(re.findall(r'data-zone1-recipe=["\']oriental-s1-(?:double-landscape|landscape-triple-portrait)["\']', html, re.IGNORECASE))
        if recipe_count != 1:
            violations.append("❌ 东方 Zone1 S1 必须且只能使用一次已登记的东方S1 asset。")
        photo_tags = re.findall(r'<[^>]+data-oriental-s1-photo\b[^>]*>', html, re.IGNORECASE)
        mixed = 'data-zone1-recipe="oriental-s1-landscape-triple-portrait"' in html or "data-zone1-recipe='oriental-s1-landscape-triple-portrait'" in html
        orientations = [re.search(r'data-photo-orientation=["\']([^"\']+)', tag).group(1) if re.search(r'data-photo-orientation=["\']([^"\']+)', tag) else None for tag in photo_tags]
        if orientations != (['landscape', 'portrait', 'portrait', 'portrait'] if mixed else ['landscape', 'landscape']):
            violations.append("❌ 东方 Zone1 S1 图片槽位必须匹配所选布局的精确方向与数量。")
        if mixed:
            row = css_rule(css, ".oriental-s1--mixed .portrait-row")
            cell = css_rule(css, ".oriental-s1--mixed .portrait-cell")
            if not css_has_px(row, "gap", 10) or not re.search(r"grid-template-columns\s*:\s*repeat\(3,\s*minmax\(0,\s*1fr\)\)", row) or not css_has_px(cell, "height", 287):
                violations.append("❌ 东方一横三竖必须使用三等宽列、10px图缝、287px竖图高度。")
        if len(re.findall(r'<[^>]+data-style-word\b[^>]*>', html, re.IGNORECASE)) != 1:
            violations.append("❌ 东方 Zone1 S1 中间必须恰好展示一个酒店风格英文单词。")
        spring_rule = css_rule(css, ".spring")
        if not re.search(r"max-width\s*:\s*480px", spring_rule, re.IGNORECASE):
            violations.append("❌ 东方 Zone1 S1 英文风格词安全宽度必须为 480px。")
        protected_classes = {
            "oriental-s1", "visual",
            "photo-stack", "photo", "photo--top", "photo--bottom", "spring", "side", "side--left",
            "side--right", "side__title", "side__rule", "side__dot", "section-copy",
            "section-copy__body",
        }
        missing_classes = sorted(name for name in protected_classes if not has_class(html, name))
        if missing_classes:
            violations.append(f"❌ 东方 Zone1 S1 缺少 canonical asset 元素：{missing_classes}。")
        geometry_rules = {
            ".oriental-s1": (("width", r"704px"),),
            ".visual": (("width", r"704px"), ("height", r"584px")),
            ".photo-stack": (("left", r"82px"), ("width", r"540px"), ("height", r"584px")),
            ".photo": (("width", r"540px"), ("height", r"287px")),
            ".photo--top": (("top", r"0(?:px)?"),),
            ".photo--bottom": (("top", r"297px"),),
            ".spring": (("left", r"50%"), ("top", r"292px"), ("opacity", r"(?:0?\.4)")),
            ".side": (("top", r"103px"), ("width", r"56px"), ("height", r"442px")),
            ".side__rule": (("width", r"1px"), ("height", r"266px"), ("opacity", r"(?:0?\.72)")),
            ".side__dot": (("width", r"8px"), ("height", r"8px"), ("border-radius", r"50%")),
            ".section-copy": (("width", r"540px"), ("gap", r"16px")),
            ".section-copy__body": (("width", r"540px"),),
        }
        for selector, requirements in geometry_rules.items():
            rule = css_rule(css, selector)
            for prop, expected in requirements:
                if not css_has(rule, prop, expected):
                    violations.append(f"❌ 东方 Zone1 S1 `{selector}` 必须保留 canonical `{prop}`。")
        if not re.search(r"margin\s*:\s*26px\s+auto\s+0", css_rule(css, ".section-copy"), re.IGNORECASE):
            violations.append("❌ 东方 Zone1 S1 图到文段间距必须为 26px。")
        body_rule = css_rule(css, ".section-copy__body")
        if not (re.search(r"font\s*:\s*400\s+24px/1\.6", body_rule, re.IGNORECASE) and re.search(r"Sky Heart|Sky_Heart", body_rule, re.IGNORECASE)):
            violations.append("❌ 东方 Zone1 S1 正文必须使用 Sky Heart Regular 24px/1.6。")
        # Opener decoration is owned by FP-ZONE1-OPENER-009, which checks
        # source parentheses and computed pseudo-elements after theme composition.
        section_title_tag = re.search(r'<h2[^>]*class=["\'][^"\']*section-copy__title[^"\']*["\'][^>]*>(.*?)</h2>', html, re.IGNORECASE | re.DOTALL)
        if section_title_tag and (re.search(r"data-oriental-title", section_title_tag.group(0), re.IGNORECASE) or re.search(r"[\[\]【】]", re.sub(r"<[^>]+>", "", section_title_tag.group(1)))):
            violations.append("❌ 东方 Zone1 文段小标题不得添加括号。")
    return violations


class Zone2ItemLabelParser(HTMLParser):
    """Count photos within each item, never within the whole facility-grid."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.items = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        classes = set((values.get('class') or '').split())
        parent = self.stack[-1] if self.stack else None
        owner = parent['owner'] if parent else None
        skip = (parent and parent['skip']) or tag in {'head', 'script', 'style', 'template'}
        in_grid = any('facility-grid' in n['classes'] for n in self.stack)
        is_item = not skip and ('data-zone2-item-id' in values or 'facility' in classes or (owner is None and in_grid and 'cell' in classes))
        node = dict(classes=classes, parent=parent, owner=owner, skip=skip, images=0)
        if is_item:
            node['owner'] = node
            node['labels'] = []
            self.items.append(node)
        owner = node['owner']
        if not skip and tag == 'img' and owner is not None:
            for ancestor in reversed(self.stack):
                if ancestor['owner'] is not owner:
                    break
                ancestor['images'] += 1
        if not skip and owner is not None and classes & {'label', 'facility__label', 'facility-overlay-label'}:
            owner['labels'].append(node)
        if tag not in VisibleModuleTextParser.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VisibleModuleTextParser.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag not in VisibleModuleTextParser.VOID and self.stack:
            self.stack.pop()


def check_zone2_item_labels(html: str) -> list[str]:
    parser = Zone2ItemLabelParser()
    parser.feed(html)
    errors = []
    for item in parser.items:
        for label in item['labels']:
            ancestor = label['parent']
            inside_single_photo = False
            while ancestor is not None and ancestor is not item:
                if ancestor['images'] == 1:
                    inside_single_photo = True
                ancestor = ancestor['parent']
            # In F1 the item itself is the photo cell.
            inside_single_photo |= 'cell' in item['classes'] and item['images'] == 1
            if item['images'] == 1 and (not inside_single_photo or 'facility__label' in label['classes']):
                errors.append("❌ zone2 单图类别标题不应放图外；单图标题必须置于对应图片底部 overlay。")
                break
            if item['images'] >= 2 and inside_single_photo:
                errors.append("❌ zone2 多图类别标题不应塞进单张图片内；多图标题只能在整组图片 section 外（底部居中或顶部居左）。")
                break
    return errors


def validate_zone2(path: pathlib.Path, html: str) -> list[str]:
    css = style_blocks(html)
    is_geometry_asset = is_zone2_geometry_asset(path)
    violations = []
    violations += check_width(html, [710, 790])
    if HEX_BLACK_RE.search(html):
        violations.append("❌ zone2 使用了 `#000/#000000` 纯黑。")
    if re.findall(r"border[\w-]*\s*:\s*[^;{}]*\b(dashed|dotted)\b", css):
        violations.append("❌ zone2 用了 dashed/dotted 线。")
    # Theme-specific module-title fonts are checked from computed styles by the
    # full-poster/Tongdui render validators. Facility labels are a separate role
    # and may legitimately use ChillDINGothic.
    if not is_geometry_asset:
        violations += check_common_text_spacing(text_segments(html))
    if ".f6" in css and re.search(r"\.facility\s*\{[^}]*gap\s*:\s*12px", css):
        violations.append("❌ `gap:12px` 直接挂在 `.facility` 上；f6 gap 应只属于内层 frame。")
    if has_zone2_content(html) and not has_zone2_module_title(html) and not is_geometry_asset:
        violations.append("❌ zone2 缺板块标题；完整输出必须有 `.z2__title` / `.pub__facility-title` 等标题结构，纯几何 asset 除外。")

    if (
        not is_geometry_asset
        and has_class(html, "facility__label--quoted")
        and (has_class(html, "facility__label--dot") or has_class(html, "facility__label--bar"))
    ):
        violations.append("❌ zone2 同一输出混用了 S2「xxx」和 S3 顶部前缀标题样式；每张海报只能选一种多图标题样式。")

    if not is_geometry_asset:
        violations += check_zone2_item_labels(html)
    return violations


def validate_public_area(path: pathlib.Path, html: str) -> list[str]:
    css = style_blocks(html)
    violations = []
    violations += check_width(html, [790])
    if HEX_BLACK_RE.search(html):
        violations.append("❌ public-area 使用了 `#000/#000000` 纯黑。")
    violations += check_title_wrap(html, ["heading__title", "pub__heading", "hotel-name", "shop__name"], module="public-area")
    violations += check_common_text_spacing(text_segments(html))
    has_z1 = has_class(html, "z1") or has_class(html, "zone1")
    has_z2 = has_zone2_content(html)
    if has_z2 and not has_zone2_module_title(html):
        violations.append("❌ public-area 检测到 zone2/设施内容但缺 zone2 板块标题。")
    if has_z1 and has_z2 and not re.search(r'data-style-variant=[\"\']modern[\"\']', html) and not has_zone1_zone2_spacing_100(html, css):
        violations.append("❌ public-area 中 zone1→zone2 未检测到 100px 子区切换间距。")
    if has_class(html, "pub__feature--with-bottom-photo"):
        extended_pair_rule = css_rule(css, ".pub__feature--v1.pub__feature--with-bottom-photo .pub__feature__pair")
        bottom_photo_rule = css_rule(css, ".pub__feature--with-bottom-photo .pub__feature__bottom-photo")
        if not extended_pair_rule or not css_has_px(extended_pair_rule, "margin-bottom", 8):
            violations.append("❌ Style E v1 追加同资产大图时，pair→大图必须沿用图片组内部 8px 间距。")
        if not bottom_photo_rule or not css_has_px(bottom_photo_rule, "margin-bottom", 24):
            violations.append("❌ Style E v1 追加同资产大图时，最后一张大图→caption 必须保持 24px。")
    if has_class(html, "pub__feature__caption--body-only"):
        body_only_rule = css_rule(css, ".pub__feature__caption.pub__feature__caption--body-only")
        body_rule = css_rule(css, ".pub__feature__caption--body-only .body")
        if not body_only_rule or not css_has(body_only_rule, "justify-content", r"center"):
            violations.append("❌ Style E v1 body-only caption 必须整体居中。")
        if not body_rule or not css_has_px(body_rule, "max-width", 540):
            violations.append("❌ Style E v1 body-only 正文容器最大宽度必须是 540px。")
        if not body_rule or not css_has(body_rule, "text-align", r"center"):
            violations.append("❌ Style E v1 body-only 正文必须按 Zone1 居中式文段规范使用 `text-align:center`。")
    return violations


def validate_rooms_long_meta_component(html: str, css: str) -> list[str]:
    if not re.search(r'data-room-meta-layout=["\']long-parenthetical["\']', html, re.IGNORECASE):
        return []
    violations = []
    root = re.search(
        r'<p[^>]*class="[^"]*\broom__meta\b[^"]*\broom__meta--split\b[^"]*"[^>]*data-room-meta-layout="long-parenthetical"[^>]*>([\s\S]*?)</p>',
        html,
        re.IGNORECASE,
    )
    if not root:
        violations.append("❌ rooms long-parenthetical 必须使用 `.room__meta.room__meta--split[data-room-meta-layout=\"long-parenthetical\"]` 根接口。")
        return violations
    fragment = root.group(1)
    positions = [fragment.find(name) for name in ("room__bed-stack", "room__meta-divider", "room__area")]
    if any(position < 0 for position in positions) or positions != sorted(positions):
        violations.append("❌ rooms long-parenthetical 必须依次包含床型双行、隔断线和面积槽。")
    bed_rule = css_rule(css, ".room__bed-stack")
    bed_span_rule = css_rule(css, ".room__bed-stack span")
    divider_rule = css_rule(css, ".room__meta-divider")
    if not (
        css_has(bed_rule, "display", r"flex")
        and css_has(bed_rule, "flex-direction", r"column")
        and css_has(bed_rule, "align-items", r"flex-end")
        and css_has(bed_rule, "text-align", r"right")
    ):
        violations.append("❌ rooms long-parenthetical 床型两行必须使用右对齐的纵向 flex stack。")
    if not (css_has(bed_span_rule, "display", r"block") and css_has(bed_span_rule, "white-space", r"nowrap")):
        violations.append("❌ rooms long-parenthetical 床型主句与补充说明/备选床型必须各自独占一行且不换行。")
    if not (
        css_has_px(divider_rule, "width", 1)
        and css_has_px(divider_rule, "height", 52)
        and css_has(divider_rule, "background", r"currentColor")
    ):
        violations.append("❌ rooms long-parenthetical 隔断线必须是 1×52px 且使用 currentColor。")
    return violations


def validate_rooms(path: pathlib.Path, html: str) -> list[str]:
    css = style_blocks(html)
    violations = []
    is_oriental_rooms = has_oriental_variant(html)
    is_long_meta_asset = path.name == "room-meta-long-parenthetical.html"
    if not is_long_meta_asset:
        violations += check_width(html, [790])
    if HEX_BLACK_RE.search(html):
        violations.append("❌ rooms 使用了 `#000/#000000` 纯黑。")
    violations += validate_rooms_long_meta_component(html, css)
    violations += check_title_wrap(html, ["heading__title", "room__name"], module="rooms")
    violations += check_common_text_spacing(text_segments(html))
    header_rule = css_rule(css, ".room__header")
    name_rule = css_rule(css, ".room__name")
    meta_rule = css_rule(css, ".room__meta")
    photos_rule = css_rule(css, ".room__photos")
    main_rule = css_rule(css, ".room__main")
    pair_rule = css_rule(css, ".room__pair")
    data_bg_rule = css_rule(css, "[data-bg]")
    oriental_header_rule = (
        css_rule(css, ".oriental-room__header")
        or css_rule(css, '[data-style-variant="oriental"] .room__header')
    )

    if has_oriental_variant(html) and (
        'data-oriental-rooms-asset="header-v1"' in html
        or 'data-oriental-rooms-asset="reference-v1"' in html
    ):
        if not oriental_header_rule or not css_has_px(oriental_header_rule, "width", 710) or not css_has_px(oriental_header_rule, "height", 72):
            violations.append("❌ 东方 rooms Header 必须使用正式 Asset 的 `710px × 72px` 几何。")
        if oriental_header_rule and not re.search(r"padding\s*:\s*0\s+22px\s+0\s+20px", oriental_header_rule, re.IGNORECASE):
            violations.append("❌ 东方 rooms Header 左右 padding 必须为 20px / 22px。")
        if oriental_header_rule and not re.search(r"background\s*:\s*(?:var\(--oriental-ink\)|#25150a)", oriental_header_rule, re.IGNORECASE):
            violations.append("❌ 东方 rooms Header 必须使用 canonical 墨色 `--oriental-ink`。")
        if not re.search(r"\.room__meta\s*\{[^}]*\b22px", css, re.IGNORECASE | re.DOTALL):
            violations.append("❌ 东方 rooms meta 必须使用 PingFang 22px。")

    if header_rule:
        if not css_has(header_rule, "display", r"flex"):
            violations.append("❌ rooms `.room__header` 必须 `display:flex`。")
        if not css_has(header_rule, "align-items", r"center"):
            violations.append("❌ rooms `.room__header` 必须 `align-items:center`，房型名和 meta 中线对齐。")
        if not css_has(header_rule, "justify-content", r"space-between"):
            violations.append("❌ rooms `.room__header` 必须 `justify-content:space-between`。")
    if name_rule:
        if not css_has(name_rule, "white-space", r"nowrap"):
            violations.append("❌ rooms `.room__name` 必须 `white-space:nowrap`；同行放不下时按32/30/28/26px实测适配，不自动改上下排版。")
        has_fixed_32 = bool(
            re.search(r"font-size\s*:\s*32px\b", name_rule, re.IGNORECASE)
            or re.search(r"font\s*:[^;{}]*\b32px(?:\s*/[^;{}\s]+)?", name_rule, re.IGNORECASE)
        )
        if not has_fixed_32:
            violations.append("❌ rooms `.room__name` 基础字号必须为32px；仅实测放不下的房型允许局部30/28/26px覆盖。")
        if is_oriental_rooms:
            has_oriental_400 = bool(
                re.search(r"font-weight\s*:\s*400", name_rule)
                or re.search(r"font\s*:[^;]*400", name_rule)
            )
            has_sky_heart = bool(re.search(r"Sky Heart Clear Serif SC|Sky_Heart_Clear_Serif_SC", name_rule))
            if not has_oriental_400 or not has_sky_heart:
                violations.append("❌ 东方 rooms `.room__name` 必须使用 Sky Heart 400；不得套用普通版 ChillDINGothic 500。")
        elif not re.search(r"font-weight\s*:\s*500", name_rule) and not re.search(r"font\s*:[^;]*500", name_rule):
            violations.append("❌ rooms `.room__name` 必须使用 ChillDINGothic Medium / font-weight:500。")
    name_variant_rules = re.findall(r"([^{}]*\.room__name[^{}]*)\{([^{}]*)\}", css, re.IGNORECASE)
    for selector, rule in name_variant_rules:
        sizes = [float(value) for value in re.findall(r"font-size\s*:\s*([0-9.]+)px\b", rule, re.IGNORECASE)]
        sizes += [float(value) for value in re.findall(r"font\s*:[^;{}]*?\b([0-9.]+)px(?:\s*/[^;{}\s]+)?", rule, re.IGNORECASE)]
        if sizes and any(size not in (32, 30, 28, 26) for size in sizes):
            violations.append(f"❌ rooms `{selector.strip()}` 房型名只能使用32/30/28/26px；是否需要缩字由ROOMS-NAME-FIT-015浏览器实测检查。")
            break
    for tag in re.findall(r"<[^>]*class=\"[^\"]*room__name[^\"]*\"[^>]*>", html, re.IGNORECASE):
        inline_style = re.search(r"style=\"([^\"]*)\"", tag, re.IGNORECASE)
        if inline_style and re.search(r"font-size\s*:\s*(?!(?:32|30|28|26)px\b)[^;]+", inline_style.group(1), re.IGNORECASE):
            violations.append("❌ rooms 房型名内联字号只能使用32/30/28/26px；不得继续缩小或放大。")
            break
    name_fragments = re.findall(r"<[^>]*class=\"[^\"]*room__name[^\"]*\"[^>]*>([\s\S]*?)</[^>]+>", html, re.IGNORECASE)
    for fragment in name_fragments:
        room_name = "".join(text_segments_from_fragment(fragment))
        if "（" in room_name or "）" in room_name:
            violations.append("❌ rooms 房型名称中的括号必须使用英文半角 `()`；禁止保留中文全角 `（）`。")
            break
    if meta_rule:
        if re.search(r"\bcolor\s*:", meta_rule, re.IGNORECASE):
            violations.append("❌ rooms `.room__meta` 不应单独写 color；必须继承 `.room__header`，与房型名同色。")
        if not css_has(meta_rule, "white-space", r"nowrap"):
            violations.append("❌ rooms `.room__meta` 必须 `white-space:nowrap`，面积/床型不拆行。")
    if photos_rule and not css_has_px(photos_rule, "gap", 12):
        violations.append("❌ rooms `.room__photos` 内部图片 gap 必须是 12px。")
    if main_rule:
        if not css_has_px(main_rule, "width", 710) or not css_has_px(main_rule, "height", 400):
            violations.append("❌ rooms `.room__main` 必须保持 `710px × 400px`。")
    if pair_rule:
        if not css_has(pair_rule, "display", r"flex"):
            violations.append("❌ rooms `.room__pair` 必须 `display:flex`。")
        if not css_has_px(pair_rule, "gap", 12):
            violations.append("❌ rooms `.room__pair` 双图间距必须是 12px。")
    if data_bg_rule and not css_has(data_bg_rule, "background-position", r"(?:center\s+bottom|50%\s+100%)"):
        violations.append("❌ rooms 所有房型图片必须居底展示；`[data-bg]` 应使用 `background-position:center bottom`（computed `50% 100%`）。")
    if ".room__pair" in css and not re.search(r"\.room__pair\s*>\s*div\s*\{[^}]*flex\s*:\s*1\s+1\s+0", css, re.DOTALL):
        violations.append("❌ rooms `.room__pair > div` 必须 `flex:1 1 0`，保证双图等宽。")

    # Inspect actual room inventory, excluding composition backdrops.
    class RoomImageScope(HTMLParser):
        def __init__(self):
            super().__init__(); self.stack = []; self.found = False; self.has_root = False
        def handle_starttag(self, tag, attrs):
            classes = set(dict(attrs).get('class', '').split())
            active = any(v for _, v in self.stack) or bool(classes & {'rooms', 'room'})
            self.has_root |= bool(classes & {'rooms', 'room'})
            if tag == 'img' and active: self.found = True
            if tag not in VisibleModuleTextParser.VOID: self.stack.append((tag, active))
        def handle_endtag(self, tag):
            for i in range(len(self.stack)-1,-1,-1):
                if self.stack[i][0] == tag:
                    del self.stack[i:]; break
        def handle_startendtag(self, tag, attrs):
            self.handle_starttag(tag, attrs)
            if tag not in VisibleModuleTextParser.VOID: self.handle_endtag(tag)
    scope = RoomImageScope(); scope.feed(html)
    if scope.found or (not scope.has_root and re.search(r"<img\b", html, re.IGNORECASE)):
        violations.append("❌ rooms 使用了 `<img>`；按规则必须用 `div + background-image`。")
    meta_fragments = re.findall(r"<[^>]*class=\"[^\"]*room__meta[^\"]*\"[^>]*>([\s\S]*?)</[^>]+>", html, re.IGNORECASE)
    for fragment in meta_fragments:
        meta_text = "".join(text_segments_from_fragment(fragment))
        if "|" in meta_text:
            violations.append("❌ rooms meta 中出现半角 `|`；应使用全角 `｜` 且两侧不加空格。")
            break
    return violations


def validate_notice(path: pathlib.Path, html: str) -> list[str]:
    css = style_blocks(html)
    violations = validate_visible_parentheses(html)
    violations += check_width(html, [790])
    if HEX_BLACK_RE.search(html):
        violations.append("❌ notice 使用了 `#000/#000000` 纯黑。")
    violations += check_title_wrap(html, module="notice")
    violations += check_common_text_spacing(text_segments(html))
    if not (re.search(r"\.item\s*\{[^}]*display\s*:\s*flex", css) or re.search(r"\.notice-item\s*\{[^}]*display\s*:\s*flex", css)):
        violations.append("❌ notice 缺 `.item{display:flex}`，hanging indent 不稳。")
    if not (re.search(r"\.content\s*\{[^}]*flex\s*:\s*1", css) or re.search(r"\.notice-content\s*\{[^}]*flex\s*:\s*1", css)):
        violations.append("❌ notice 缺 `.content{flex:1}`，折行无法稳定 hanging indent。")
    if re.search(r"text-indent\s*:\s*-", css):
        violations.append("❌ notice 仍在用负 `text-indent` 伪装 hanging indent。")
    tag_rule = css_rule(css, ".item .tag") or css_rule(css, ".notice-item .tag") or css_rule(css, ".tag")
    content_rule = css_rule(css, ".item .content") or css_rule(css, ".notice-item .content") or css_rule(css, ".content")
    list_rule = css_rule(css, ".notice-list")
    if tag_rule:
        if not re.search(r"font-weight\s*:\s*(?:600|semibold|var\()", tag_rule, re.IGNORECASE):
            violations.append("❌ notice `【XX】` tag 必须 Semibold / font-weight:600。")
        if not css_has(tag_rule, "flex-shrink", r"0"):
            violations.append("❌ notice `【XX】` tag 必须 `flex-shrink:0`，避免被挤压。")
        if not css_has(tag_rule, "white-space", r"nowrap"):
            violations.append("❌ notice `【XX】` tag 必须 `white-space:nowrap`，不能折成两行。")
    if content_rule and not css_has(content_rule, "min-width", r"0"):
        violations.append("❌ notice `.content` 必须 `min-width:0`，长文案才能在 flex 中稳定换行。")
    if list_rule:
        if re.search(r"padding-(?:left|right)\s*:\s*(?!0\b)[^;]+", list_rule, re.IGNORECASE):
            violations.append("❌ notice `.notice-list` 不应额外加左右 padding；左右边距由 notice section 的 40px 承担。")
        if re.search(r"padding\s*:\s*(?!0(?:px)?(?:\s|;))[^;]*\s+(?!0(?:px)?(?:\s|;))[^;]+", list_rule, re.IGNORECASE):
            violations.append("❌ notice `.notice-list` 疑似有水平 padding；不要叠加成假性 80px。")
    tag_fragments = re.findall(r"<[^>]*class=\"[^\"]*(?:^|\s)tag(?:\s|$)[^\"]*\"[^>]*>([\s\S]*?)</[^>]+>", html, re.IGNORECASE)
    for fragment in tag_fragments:
        tag_text = "".join(text_segments_from_fragment(fragment)).strip()
        if tag_text and not re.match(r"^【[^】]+】$", tag_text):
            violations.append("❌ notice tag 必须使用全角 `【】` 包裹，且 tag 内不混入正文。")
            break
    notice_contract = pathlib.Path(__file__).resolve().parents[1] / 'skills/hotel-poster-notice/references/gate-contract.json'
    required_refund = next(rule['assert']['required_content'] for rule in json.loads(notice_contract.read_text(encoding='utf-8'))['rules'] if rule['id'] == 'NOTICE-REQUIRED-REFUND-TAIL-005')
    item_fragments = re.findall(r'<div\b[^>]*class="[^"]*\bitem\b[^"]*"[^>]*>([\s\S]*?)</div>', html, re.IGNORECASE)
    if not item_fragments:
        violations.append("❌ notice 至少需要一条须知，且末条必须是固定【退改规则】。")
    else:
        last_text = "".join(text_segments_from_fragment(item_fragments[-1]))
        normalized_last = re.sub(r"\s+", "", last_text).rstrip("。")
        normalized_required = re.sub(r"\s+", "", f"【退改规则】{required_refund}")
        if not normalized_last.endswith(normalized_required):
            violations.append("❌ notice 最后一条必须是固定【退改规则】，缺失时应自动补齐，且其后不得再有其他条目。")
    return violations


VALIDATORS = {
    "hero": validate_hero,
    "full-poster": validate_full_poster,
    "package": validate_package,
    "zone1": validate_zone1,
    "zone2": validate_zone2,
    "public-area": validate_public_area,
    "rooms": validate_rooms,
    "notice": validate_notice,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate hotel poster module html.")
    parser.add_argument("module", choices=sorted(VALIDATORS))
    parser.add_argument("path")
    parser.add_argument("--plan", help="Frozen asset plan for layout-specific full-poster Hero checks")
    args = parser.parse_args()

    path = pathlib.Path(args.path).expanduser()
    if not path.exists():
        print(f"[missing] {path}", file=sys.stderr)
        return 1
    if path.suffix.lower() != ".html":
        print(f"[skip] {path} (not html)")
        return 0

    html = read_html(path)
    if args.module == 'full-poster':
        try:
            plan = json.loads(pathlib.Path(args.plan).expanduser().read_text(encoding='utf-8')) if args.plan else None
            if plan is not None and not isinstance(plan, dict):
                raise ValueError('plan must be an object')
        except (OSError, ValueError) as exc:
            print(f'[failed] cannot read asset plan: {exc}', file=sys.stderr)
            return 1
        violations = validate_full_poster(path, html, plan)
    else:
        violations = VALIDATORS[args.module](path, html)
    if violations:
        print(f"=== {args.module} | {path} ===")
        for item in violations:
            print(item)
        return 1

    print(f"[ok] {args.module} | {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
