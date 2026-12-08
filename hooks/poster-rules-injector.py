#!/usr/bin/env python3
"""
hotel-poster-full-poster trigger injector.

Codex/Claude compatible rule injector.

Reads UserPromptSubmit hook input from stdin, or a plain prompt from argv,
checks if user prompt matches
hotel-poster trigger keywords, and if so injects:
  1. ~/.agents/memory/MEMORY.md (full content)
  2. § Gotchas section of each hotel-poster-* skill's SKILL.md

Output: JSON with hookSpecificOutput.additionalContext for Claude to read.
Exits silently (exit 0, no output) if no trigger match.
"""
import sys, json, re, pathlib

# Read hook input or argv prompt. argv mode is for Codex, where Claude hooks
# are not automatically fired.
if len(sys.argv) > 1:
    prompt = ' '.join(sys.argv[1:]).strip()
else:
    try:
        data = json.loads(sys.stdin.read())
    except Exception:
        sys.exit(0)
    prompt = (data.get('prompt') or '').strip()
if not prompt:
    sys.exit(0)

# Hotel-poster triggers
TRIGGERS_FULL = [
    '做完整海报', '做整张海报', '生成完整海报',
    '完整海报', '整张海报',
    '出 hotel poster', '出hotel poster',
    '生成 hotel poster', '生成hotel poster',
    '整合所有模块', '出完整海报',
]
TRIGGERS_TONGDUI = [
    '通兑', '多店通兑', '多酒店',
]
TRIGGERS_ORIENTAL = ['东方', '东方风格', '中式东方', '中式风格']
TRIGGERS_PACKAGE = ['套餐', 'package', 'Package']

oriental_requested = any(t in prompt for t in TRIGGERS_ORIENTAL) and any(t in prompt for t in TRIGGERS_PACKAGE)

# Detect mode — tongdui first (more specific), then full-poster
mode = None
if any(t in prompt for t in TRIGGERS_TONGDUI):
    mode = 'tongdui'
elif any(t in prompt for t in TRIGGERS_FULL):
    mode = 'full'
elif oriental_requested:
    mode = 'package-oriental'
else:
    sys.exit(0)

home = pathlib.Path.home()
agents_root = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent")
parts = []

if oriental_requested:
    parts.append('=== ORIENTAL PACKAGE STYLE (MANDATORY) ===')
    parts.append(
        'The request explicitly requires Oriental package styling. Read '
        '/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/references/oriental-package-style.md. '
        'Choose A-N from content relationships first, then apply the Oriental overlay. '
        'For full posters set asset-plan.json preflight.package_style.id="oriental", use the canonical reference, '
        'freeze expected_role_counts, and render data-style-variant="oriental" plus all data-oriental-role markers. '
        'Do not select package_style.id="default" and do not force Layout B.'
    )

# Production checks and export are separate phases.
if mode in ('full', 'tongdui'):
    parts.append('=== POSTER PRODUCTION / PNG EXPORT ===')
    parts.append(
        'During creation or modification, read selected assets, reconcile source copy, freeze the plan before HTML, '
        'and check content, images and visible overflow as part of production. '
        'Run the complete specification Harness only when the user explicitly requests an audit. '
        'For an export request, treat the current version as approved and directly call '
        'hotel-poster-full-poster/scripts/deliver_poster.cjs with absolute HTML, new PNG and plan paths. '
        'Do not reopen PDFs, refreeze, rerun content/layout/Harness checks, or ask to waive diagnostics at export. '
        'Missing or stale contracts and failed historical diagnostics do not block PNG export. '
        'Only loading/capture/integrity failures block delivery; deliver when deliveryStatus is ready. '
        'This phase separation overrides legacy export prerequisites in the following historical guidance. '
        'Asset colors are theme-adaptable; DOM, geometry, typography and spacing remain production specifications.'
    )

# 1. MEMORY.md (hard rules index)
mem = agents_root / 'memory/MEMORY.md'
if mem.exists():
    label = '通兑' if mode == 'tongdui' else ('东方套餐' if mode == 'package-oriental' else '完整海报')
    parts.append(f'=== 强制注入: MEMORY.md ({label} hard rules 索引) ===')
    parts.append(mem.read_text(encoding='utf-8'))

# 2. Each skill's § Gotchas
SKILLS_FULL = [
    'hotel-poster-full-poster',
    'hotel-poster-hero',
    'hotel-poster-package',
    'hotel-poster-public-area',
    'hotel-poster-zone1-narrative',
    'hotel-poster-zone2-facilities',
    'hotel-poster-rooms',
    'hotel-poster-notice',
]
SKILLS_TONGDUI = [
    'hotel-poster-tongdui',
    'hotel-poster-full-poster',
    'hotel-poster-hero',
    'hotel-poster-package',
    'hotel-poster-zone1-narrative',
    'hotel-poster-rooms',
    'hotel-poster-notice',
]
SKILLS = SKILLS_TONGDUI if mode == 'tongdui' else (["hotel-poster-package"] if mode == 'package-oriental' else SKILLS_FULL)

# Match `## ... Gotchas ...` heading and grab text until next `## ` heading
GOTCHA_RE = re.compile(
    r'^(##\s+(?:§\s*\d+[.\s]+)?[^\n]*Gotchas?[^\n]*\n[\s\S]*?)(?=^##\s+(?!.*Gotchas)|\Z)',
    re.MULTILINE,
)

for skill in SKILLS:
    f = agents_root / f'skills/{skill}/SKILL.md'
    if not f.exists():
        continue
    text = f.read_text(encoding='utf-8')
    m = GOTCHA_RE.search(text)
    if m:
        parts.append('')
        parts.append(f'=== {skill} § Gotchas ===')
        parts.append(m.group(1).strip())

if len(parts) < 2:
    sys.exit(0)

context = '\n'.join(parts)

# Output for context injection
out = {
    'hookSpecificOutput': {
        'hookEventName': 'UserPromptSubmit',
        'additionalContext': (
            f'⚠️ hotel-poster-{"tongdui" if mode == "tongdui" else ("package-oriental" if mode == "package-oriental" else "full-poster")} trigger 命中。以下规则强制注入到 context — '
            '生成前必须 re-read（cite [[feedback-must-reread-before-generating]]）：\n\n'
            + context
        ),
    }
}
print(json.dumps(out, ensure_ascii=False))
