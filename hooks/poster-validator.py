#!/usr/bin/env python3
"""
hotel-poster-full-poster validator (PostToolUse on Write, or Codex argv mode).

Reads PostToolUse hook input from stdin, or a file path from argv. If a *.html file was just written
under ~/Downloads/*-full-poster*/ or anywhere matching hotel-poster pattern,
runs hard-rule checks against the HTML content and reports violations.

Output: JSON with hookSpecificOutput.additionalContext to alert Claude if
violations found. Silent if no violations or not a poster HTML.

Checks (each maps to a hard rule):
  1. Width 790 — body or .poster width:790px
  2. No #000 — `#000` color (cite [[feedback-color-consistency]] § 4.3)
  3. Section title 标准化 — must be 套餐详情/房型介绍/购买须知 only
  4. Module spacing — hero→pkg 100, pkg→公区 100, 公区→rooms 100, rooms→notice 100, notice末 80
  5. Title not wrapped — <br> in 标题 element (heuristic)
  6. Module ordering present — hero, pkg, gongqu, rooms, notice classes
"""
import sys, json, re, pathlib
from html.parser import HTMLParser
from typing import Optional


class PosterStructureParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.node_stack = []
        self.sections = []
        self.global_h2s = []
        self._seq = 0

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        classes = set((attr_map.get('class') or '').split())
        node = {
            'tag': tag,
            'classes': classes,
            'text': [],
            'h2s': [],
            'desc_classes': set(),
            'seq': self._seq,
        }
        self._seq += 1
        for open_node in self.node_stack:
            if open_node['tag'] == 'section':
                open_node['desc_classes'].update(classes)
        self.node_stack.append(node)

    def handle_data(self, data):
        if not data.strip():
            return
        for node in self.node_stack:
            node['text'].append(data)

    def handle_endtag(self, tag):
        if not self.node_stack:
            return
        node = self.node_stack.pop()
        while node['tag'] != tag and self.node_stack:
            node = self.node_stack.pop()
        text = ''.join(node['text']).strip()
        if tag == 'h2':
            self.global_h2s.append(text)
            for open_node in reversed(self.node_stack):
                if open_node['tag'] == 'section':
                    open_node['h2s'].append(text)
                    break
        if tag == 'section':
            node['text'] = text
            self.sections.append(node)


def parse_structure(html: str):
    parser = PosterStructureParser()
    parser.feed(html)
    return parser.sections, parser.global_h2s


def classify_section(section: dict) -> Optional[str]:
    classes = section['classes']
    desc = section['desc_classes']
    h2s = set(section['h2s'])
    text = section['text']
    if 'hero' in classes:
        return 'hero'
    if 'pkg-section' in classes or 'package-section' in classes or '套餐详情' in h2s:
        return 'pkg-section'
    if 'rooms-section' in classes or '房型介绍' in h2s or 'rooms' in desc:
        return 'rooms-section'
    if 'notice-section' in classes or '购买须知' in h2s or 'notice-list' in desc:
        return 'notice-section'
    if (
        'gongqu-section' in classes
        or 'public-section' in classes
        or 'gongqu-intro' in desc
        or 'z1-intro' in desc
        or 'z2' in desc
        or ('地址' in text and ('酒店' in text or '民宿' in text or '安合ANAHATA' in text))
    ):
        return 'gongqu-section'
    return None

ARGV_MODE = len(sys.argv) > 1
EXPLICIT_FULL_POSTER = ARGV_MODE and '--full-poster' in sys.argv[2:]

def skip_or_fail(reason):
    if ARGV_MODE:
        print('[POSTER-CHECK] ' + ('failed: ' if EXPLICIT_FULL_POSTER else 'skipped: ') + reason)
    sys.exit(2 if EXPLICIT_FULL_POSTER else 0)

# Internal handoff for validated Package N title state only.
PACKAGE_TITLE_NONE = ARGV_MODE and '--package-title-none' in sys.argv[2:]
if ARGV_MODE:
    data = {
        'tool_name': 'Write',
        'tool_input': {'file_path': sys.argv[1]},
    }
else:
    try:
        data = json.loads(sys.stdin.read())
    except Exception:
        sys.exit(0)

tool_name = data.get('tool_name', '')
if tool_name not in ('Write', 'Edit'):
    sys.exit(0)

# get file_path (Write) or file_path (Edit)
fp = (
    data.get('tool_input', {}).get('file_path')
    or data.get('tool_response', {}).get('filePath')
    or ''
)
if not fp.endswith('.html'):
    skip_or_fail('input is not HTML')

# Heuristic: only trigger on full-poster OUTPUT files (not on module asset templates)
# Skip: skill asset templates under ~/.agents/skills/hotel-poster-*/assets/ — these are
# figma 1:1 references (single module), not full posters
if not EXPLICIT_FULL_POSTER and '/skills/hotel-poster-' in fp and '/assets/' in fp:
    skip_or_fail('module asset; not auto-selected as full poster')
# Skip tongdui files — handled by tongdui-validator.py
if not EXPLICIT_FULL_POSTER and 'tongdui' in fp:
    skip_or_fail('tongdui has its own validator')
if not EXPLICIT_FULL_POSTER and 'full-poster' not in fp:
    skip_or_fail('path not auto-selected as full poster')

p = pathlib.Path(fp)
if not p.exists():
    skip_or_fail('input file missing')

try:
    html = p.read_text(encoding='utf-8')
except Exception:
    skip_or_fail('input file unreadable')

violations = []

# OPT-OUT mechanism: HTML can declare `<!-- VALIDATOR-OPTOUT: canonical-structure | reason: ... -->`
# to skip the 5-module canonical structure checks (#4 module spacing, #6 module ordering, #7 required section titles).
# Use ONLY when user explicitly chose a non-canonical structure (e.g., fused multi-tenant shop-section).
# DECISION LOG (#12) is still required to document the alternative.
optout_canonical = bool(re.search(
    r'<!--\s*VALIDATOR-OPTOUT:\s*canonical-structure\s*\|\s*reason:',
    html, re.IGNORECASE
))

# 1. Width 790 — must have width:790px somewhere
if not re.search(r'width\s*:\s*790px', html):
    violations.append('❌ 海报宽度 ≠ 790px (cite [[feedback-no-overflow]])')

# 1b. .poster must have overflow:hidden (兜底任何子元素 overflow 不可视见, cite [[feedback-no-overflow]] + 用户 2026-05-22)
poster_match = re.search(r'\.poster\s*\{[^}]*\}', style_blocks if 'style_blocks' in dir() else html)
if poster_match and 'overflow:hidden' not in poster_match.group(0).replace(' ', ''):
    violations.append(
        '❌ .poster 缺 `overflow:hidden` 兜底 — 任何子元素 (含 absolute 定位 tag/title) '
        '不能溢出 790 视觉宽。加 `overflow:hidden` 强制 clip (cite [[feedback-no-overflow]] + 用户 2026-05-22 规定)'
    )

# 2. No #000 / #000000 (cite [[feedback-color-consistency]] § 4.3)
# allow rgba(0,0,0,...) since that's used for transparent overlays
if re.search(r'#000(?![0-9a-fA-F])|#000000', html):
    violations.append('❌ 用了 #000 / #000000 纯黑 (cite [[feedback-color-consistency]] § 4.3 — 应用图包气质色)')

sections, parsed_h2s = parse_structure(html)

# 3. Section title 标准化 — use parsed h2 texts instead of raw regex-only matching
h2s = parsed_h2s
ALLOWED_TITLES = {'套餐详情', '公区介绍', '房型介绍', '购买须知'}
for h2 in h2s:
    text = h2.strip()
    if text and text not in ALLOWED_TITLES and not text.startswith('丰富'):  # exclude 公区 if any
        # check if it looks like a section title (short, headline-like)
        if 2 <= len(text) <= 12 and ('详情' in text or '介绍' in text or '须知' in text or '展示' in text or '提示' in text):
            violations.append(f'⚠️ section title "{text}" 不在标准化集合 ({ALLOWED_TITLES}) (cite [[full-poster SKILL § 5]])')

# prompt-only hero: full-poster skill allows no hero HTML when hero is produced upstream as prompt.
# detect via DECISION comment or prompt-only placeholder wording.
hero_prompt_only = bool(re.search(r'DECISION:\s*hero\s*=.*prompt-?only', html, re.IGNORECASE))
# Explicit omission is a separate user-requested branch, not an upstream prompt.
hero_omitted = bool(re.search(r'DECISION:\s*hero\s*=\s*omitted by user', html, re.IGNORECASE))
hero_prompt_only = hero_prompt_only or hero_omitted

modern_style = bool(re.search(r'data-style-variant=[\"\']modern[\"\']', html))

# 4. Module spacing — check for 72/100/100/100/80 (skip if canonical-structure opt-out)
if not optout_canonical and not modern_style:
    generic_section_spacing = bool(re.search(r'\.section\s*\{[^}]*padding\s*:\s*100px\s+40px\s+0', html))
    spacing_hints = {
        'hero→pkg 100': r'\.(?:pkg|package-section)[^{]*\{[^}]*(?:padding-top\s*:\s*100px|padding\s*:\s*100px(?:\s|;|}))',
        'pkg→公区 100': r'\.(?:gongqu|public-section)[^{]*\{[^}]*padding-top\s*:\s*100px',
        '公区→rooms 100': r'\.rooms-section[^{]*\{[^}]*padding-top\s*:\s*100px',
        'notice末 80': r'\.(notice|notice-section)[^{]*\{[^}]*(?:padding-bottom\s*:\s*(80|84)px|padding\s*:\s*[^;}]*(80|84)px)',
    }
    for label, pattern in spacing_hints.items():
        if hero_prompt_only and label == 'hero→pkg 100':
            continue
        if generic_section_spacing and label in {'pkg→公区 100', '公区→rooms 100'}:
            continue
        if not re.search(pattern, html):
            violations.append(f'⚠️ {label} 间距未验证（pattern 没找到，可能不合规）')

# 5. Title 换行 — use the shared role-aware DOM parser.
# Canonical opener semantics are validated separately by the full-poster gate;
# retain historical exact-token exemptions for other approved title roles.
# Reuse the module-owned DOM parser: recognize nested inline markup and the
# canonical opener role instead of maintaining a second heading regex.
import importlib.util
_title_spec = importlib.util.spec_from_file_location(
    'poster_module_title_owner', pathlib.Path(__file__).with_name('poster-module-validator.py')
)
_title_owner = importlib.util.module_from_spec(_title_spec)
_title_spec.loader.exec_module(_title_owner)
EXEMPT_CLASSES = ['heading__title', 'pub__heading', 'hotel-name', 'shop__name']
violations.extend(_title_owner.check_title_wrap(html, EXEMPT_CLASSES))

# 6. Module ordering — semantic section classification first, class-name regex second
ordered_classes = []
seen = set()
for section in sorted(sections, key=lambda s: s['seq']):
    mod = classify_section(section)
    if mod and mod not in seen:
        ordered_classes.append(mod)
        seen.add(mod)
expected = ['hero', 'pkg-section', 'gongqu-section', 'rooms-section', 'notice-section']
expected_no_hero = ['pkg-section', 'gongqu-section', 'rooms-section', 'notice-section']
allowed_orders = [expected_no_hero] if hero_prompt_only else [expected]
if not optout_canonical and not modern_style and ordered_classes not in allowed_orders:
    violations.append(
        f'⚠️ 模块顺序不对 (got {ordered_classes}, expected {allowed_orders[0]}) '
        '— hero prompt-only 时允许从 pkg 开始，否则必须 hero→pkg→公区→rooms→notice'
    )

# 7. 套餐详情 / 房型介绍 / 购买须知 must each appear exactly once (skip if canonical opt-out)
EN_MAP = {'套餐详情': 'PACKAGE DETAILS', '房型介绍': 'ROOMS' if modern_style else 'ROOM SELECTION', '购买须知': 'PURCHASE NOTES' if modern_style else 'RESERVATION TERMS'}
if not optout_canonical:
    for required, en in EN_MAP.items():
        if required == '套餐详情' and PACKAGE_TITLE_NONE:
            continue  # validated Package N title state; Rooms/Notice remain required
        cnt = sum(1 for h2 in h2s if h2 == required)
        if cnt < 1:
            violations.append(f'⚠️ section title "{required}" 缺失 (cite [[full-poster SKILL § 5]])')
        else:
            # 7b. each section title must be followed by EN 副标 div (cite full-poster § 5, 2026-05-22 用户规定)
            #     pattern: <h2>CN</h2>(any whitespace)<div class="section-title__en">EN</div>
            en_pattern = rf'>{re.escape(required)}</h2>\s*<div[^>]*class="[^"]*section-title__en[^"]*"[^>]*>\s*{re.escape(en)}\s*</div>'
            if not re.search(en_pattern, html):
                violations.append(
                    f'⚠️ section title "{required}" 缺 EN 副标 "{en}" — '
                    f'必须紧跟 `<div class="section-title__en">{en}</div>` '
                    f'(cite full-poster § 5, 2026-05-22 用户规定)'
                )

# 8. 跨 module 字体一致 — 禁止未授权装饰字体
#    (cite [[full-poster SKILL § 2]] — 仅例外允许 zone2 label + rooms 房型名 使用 ChillDINGothic)
FORBIDDEN_FONTS = ['FliggyFont', 'Fliggy Sans', 'SourceHan', 'Source Han', '微软雅黑', '黑体']
# Extract CSS within <style>...</style> tags only (avoid HTML body text false positives)
style_blocks = '\n'.join(re.findall(r'<style[^>]*>(.*?)</style>', html, re.DOTALL | re.IGNORECASE))
font_violations = []
for f in FORBIDDEN_FONTS:
    # match font name as quoted string OR as identifier preceded/followed by font separators
    pat = re.compile(rf'["\']{re.escape(f)}["\']', re.IGNORECASE)
    matches = pat.findall(style_blocks)
    if matches:
        font_violations.append(f'{f} ({len(matches)} 处)')
if font_violations:
    violations.append(
        f'❌ 跨 module 字体不一致 — 用了禁用装饰字体: {", ".join(font_violations)}。'
        '必须统一 Songti SC Bold (标题) + PingFang SC Regular (正文) + DIN Alternate (数字) '
        '(cite [[full-poster SKILL § 2]])'
    )

# 9. Hero 主标 ≤ 5 字 (品牌短名规则, cite hero SKILL § 188-195 + full-poster § 7)
#    Find <h1 class="hero__title">「XXX」</h1> and check inner length
hero_title_match = re.search(r'<h1[^>]*hero__title[^>]*>(.*?)</h1>', html, re.DOTALL)
if hero_title_match:
    raw = re.sub(r'<[^>]+>', '', hero_title_match.group(1)).strip()
    # strip wrapping 「」「
    inner = re.sub(r'^[「『\[\(（《]+|[」』\]\)）》]+$', '', raw).strip()
    if len(inner) > 5:
        violations.append(
            f'❌ Hero 主标 "{inner}" 共 {len(inner)} 字超过 5 字上限 — '
            'hero 主标必须是 3-5 字品牌短名 (取首段切到第一个 · 之前)，'
            '不能照搬 wireframe 全名 (cite hero SKILL § 188-195 / full-poster § 7)'
        )

# Build text_segments: remove head/comments/style, then split rest by HTML tags
# (used by both check 10b and check 11)
no_head = re.sub(r'<head[^>]*>.*?</head>', '', html, flags=re.DOTALL | re.IGNORECASE)
no_style = re.sub(r'<style[^>]*>.*?</style>', '', no_head, flags=re.DOTALL | re.IGNORECASE)
no_comments = re.sub(r'<!--.*?-->', '', no_style, flags=re.DOTALL)
text_segments = re.split(r'<[^>]+>', no_comments)

# 10d. 价格 lab 禁出 "连住" 修饰词 (cite [[feedback-drop-lianzhu-modifier]] 2026-05-25)
#       只查 .lab / .price 类 span 上下文 (价格 lab 区域), 不动 benefits/rules 整句的"连住"动词
#       简化: 检查所有 "连住" 出现的 segment 是否前后跟价格数字 (强 signal: lab/num 上下文)
lianzhu_matches = re.findall(r'>([^<]*连住[^<]*)<', no_style)
suspect_lianzhu = []
for m in lianzhu_matches:
    seg = m.strip()
    # 短 segment + 含晚字 = 价格 lab; 长 segment (整句) = benefits/rules 文案 (放行)
    if len(seg) < 12 and ('晚' in seg or '元起' in seg or '天' in seg):
        suspect_lianzhu.append(seg)
if suspect_lianzhu:
    violations.append(
        f'❌ 价格 lab 出现 "连住" 修饰词 ({len(suspect_lianzhu)} 处): {suspect_lianzhu[:3]} — '
        '必须去掉, 只保留 "N晚" / "N天N晚" 等核心 (cite [[feedback-drop-lianzhu-modifier]])'
    )

# 10c. 隔断线禁 dashed/dotted (cite full-poster § 7 + 用户 2026-05-25 规定)
dashed_matches = re.findall(r'border[\w-]*\s*:\s*[^;{}]*\b(dashed|dotted)\b', style_blocks)
if dashed_matches:
    violations.append(
        f'❌ 用了 dashed/dotted 隔断线 ({len(dashed_matches)} 处): {list(set(dashed_matches))} — '
        '必须 solid (cite full-poster § 7 + 2026-05-25 用户规定)'
    )

# 10b. CJK-digit / CJK-Latin / ｜ 两侧无空格 (cite [[feedback-no-added-cjk-digit-spaces]])
cjk_digit_violations = []
for seg in text_segments:
    seg_stripped = seg.strip()
    if not seg_stripped:
        continue
    patterns = [
        (r'[一-鿿] +\d', 'CJK 空格 digit'),
        (r'\d +[一-鿿]', 'digit 空格 CJK'),
        (r'[一-鿿] +[A-Za-z]', 'CJK 空格 Latin'),
        (r'[A-Za-z] +[一-鿿]', 'Latin 空格 CJK'),
        (r'[一-鿿0-9] +[｜]', 'CJK/digit 空格 ｜'),
        (r'[｜] +[一-鿿0-9]', '｜ 空格 CJK/digit'),
        (r'[一-鿿] +/[一-鿿]?|[一-鿿]/+ +[一-鿿]', 'CJK 空格 / (斜杠两侧禁空格)'),
        (r'[一-鿿] +、|、 +[一-鿿]', 'CJK 空格 、 (顿号两侧禁空格)'),
    ]
    for pat, label in patterns:
        found = re.findall(pat, seg)
        for f in found:
            cjk_digit_violations.append(f'{label}: "{f}"')
if cjk_digit_violations:
    samples = list(set(cjk_digit_violations))[:6]
    violations.append(
        f'❌ 数字/Latin/｜ 两侧加了空格 ({len(cjk_digit_violations)} 处, 例: {samples}) '
        '— 严格按 wireframe 紧贴, 不加空格 (cite [[feedback-no-added-cjk-digit-spaces]])'
    )

# 11. 中文 · 间隔号两侧无空格 (cite [[feedback-middledot-no-spaces]])
# (reuses text_segments built above; chars in separate <span>s vertical stack already split out)
middledot_violations = []
for seg in text_segments:
    # match ' · ' adjacent to CJK/Latin within one segment
    found = re.findall(r'[一-鿿A-Za-z][ \t]+·|·[ \t]+[一-鿿A-Za-z]', seg)
    middledot_violations.extend(found)
if middledot_violations:
    samples = list(set(middledot_violations))[:5]
    violations.append(
        f'❌ 中文 · 间隔号两侧加了空格 ({len(middledot_violations)} 处, 例: {samples}) '
        '— `·` 两侧不允许加空格，紧贴原样 (cite [[feedback-middledot-no-spaces]])'
    )

# 12b. Asset-aware internal spacing: Layout L keeps 34px.
# Other legacy edge cards retain the zero-tail rule. Full-poster render checks
# independently measure the actual 100px gap from the painted card edge.
cb_match = re.search(r'\.combined-block\s*\{[^}]*padding\s*:\s*([^;}]+)[;}]', style_blocks)
if cb_match:
    padding_val = cb_match.group(1).strip()
    # parse shorthand: 1 val (all 4) / 2 vals (v h) / 3 vals (t h b) / 4 vals (t r b l)
    parts = padding_val.split()
    if len(parts) == 1:
        bottom = parts[0]
    elif len(parts) == 2:
        bottom = parts[0]
    elif len(parts) == 3:
        bottom = parts[2]
    elif len(parts) == 4:
        bottom = parts[2]
    else:
        bottom = '?'
    internal_breathing = bool(re.search(r'class=[\"\'][^\"\']*single-price-roomlist(?:\s|[\"\'])', html))
    expected_bottom = {'34px'} if internal_breathing else {'0', '0px'}
    if bottom not in expected_bottom:
        violations.append(f'❌ .combined-block padding-bottom = {bottom}; selected asset requires {sorted(expected_bottom)}. Card padding and the next module’s 100px entry gap are distinct.')
    if internal_breathing and re.search(r'\.combined-block\s*\{[^}]*margin-bottom\s*:\s*-', style_blocks):
        violations.append('❌ combined-block negative margin cancels required card-internal breathing.')

# 12. DECISION LOG 强制注释 — 每个 module 必须有 <!-- DECISION: ... --> 证明走了决策表
#     格式: <!-- DECISION: {module} = Layout {X} | signal: {wireframe 数据特征} | cite: {SKILL § N} -->
#     目的: 防 Claude 默认套上次 layout, 强制走每个 module § 决策表 (anti-inertia bias)
DECISION_REQUIRED = {
    'hero':    r'<!--\s*DECISION:\s*hero\s*=',
    'package': r'<!--\s*DECISION:\s*package\s*=',
    'gongqu':  r'<!--\s*DECISION:\s*(gongqu|公区|zone1|public-area)\s*=',
    'rooms':   r'<!--\s*DECISION:\s*rooms\s*=',
}
missing_decisions = []
for mod, pat in DECISION_REQUIRED.items():
    if not re.search(pat, html, re.IGNORECASE):
        missing_decisions.append(mod)
if missing_decisions:
    violations.append(
        f'❌ 缺失 DECISION LOG 注释: {missing_decisions} — 每个 module 必须在 HTML 写 '
        '`<!-- DECISION: {module} = Layout {X} | signal: {wireframe特征} | cite: {SKILL § N} -->` '
        '证明走了决策表 (anti-inertia bias, cite full-poster § 0 Step 4)'
    )
# Decision quality: each DECISION comment must contain BOTH "signal:" and "cite:" keywords
# (the proof of走了决策表 — Layout 字面不强求, 因为 zone1/yuemushan/minimal 等也是 layout 名)
decision_blocks = re.findall(r'<!--\s*DECISION:[^-]*(?:-(?!->)[^-]*)*-->', html, re.IGNORECASE)
for block in decision_blocks:
    if not all(k.lower() in block.lower() for k in ['signal:', 'cite:']):
        violations.append(
            f'❌ DECISION 注释格式不全 (缺 signal: 或 cite:): {block[:120]} '
            '— 完整格式: `<!-- DECISION: hero = Layout F | signal: 3-字 brand | cite: hero SKILL § 12 -->`'
        )

if not violations:
    if ARGV_MODE:
        print('[POSTER-CHECK] passed')
    sys.exit(0)

# Report violations to Claude via additionalContext
msg_lines = [
    f'⚠️⚠️⚠️ hotel-poster validator 发现 {len(violations)} 处违规 (file: {fp}):',
    '',
] + violations + [
    '',
    '请立即修复违规再交付。cite [[feedback-must-reread-before-generating]] / [[feedback-must-audit-after-generating]]。',
]

payload = {
    'systemMessage': f'⚠️ {len(violations)} 处规则违规 — 见上下文',
    'hookSpecificOutput': {
        'hookEventName': 'PostToolUse',
        'additionalContext': '\n'.join(msg_lines),
    }
}
if ARGV_MODE:
    print('\n'.join(msg_lines))
    sys.exit(2)
else:
    print(json.dumps(payload, ensure_ascii=False))
