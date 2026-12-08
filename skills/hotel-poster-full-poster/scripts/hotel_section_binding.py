"""Render confirmed semantic bindings; never infer sections from folder count.
Implements existing Full Poster Step 1.5 and FP-ZONE1-OPENER-009.
"""
import html
import re
from pathlib import Path


# Full Poster owns this rule for both single-store and exchange posters.
OPENER_LAYOUT_CSS = '.opener__name[data-opener-title-mode="semantic-two-line"]{line-height:1.2}'


def normalize(text):
    return re.sub(r'\s+', '', text or '').replace('（','(').replace('）',')')


def render_opener(name, address='', lines=None, oriental=False):
    lines = lines or [name]
    if len(lines) not in (1, 2) or normalize(''.join(lines)) != normalize(name):
        raise ValueError('opener display lines must preserve the full source name')
    if any(not line.strip() for line in lines):
        raise ValueError('empty opener line')
    mode = 'single' if len(lines) == 1 else 'semantic-two-line'
    brackets = oriental and not re.search(r'\([^()]+\)', normalize(name))
    flag = ' data-oriental-title' if brackets else ''
    text = '<br>'.join(html.escape(line.replace('（','(').replace('）',')')) for line in lines)
    return (f'<header class="zone1-opener"><h2 class="opener__name zone1-opener__title" '
            f'data-opener-content-model="canonical-text-v1" data-opener-title-mode="{mode}" '
            f'data-opener-title-source="{html.escape(name, quote=True)}"{flag}>{text}</h2>'
            f'<div class="heading__addr">{html.escape(address)}</div></header>')


def bind_sections(content, manifest, images, modules, oriental=False):
    sections = content['zone1']['sections']
    by_id = {s['id']: s for s in sections}
    if len(by_id) != len(sections):
        raise ValueError('duplicate section id')
    refs = manifest['zone1_sections']
    if sorted(r['section_id'] for r in refs) != sorted(by_id):
        raise ValueError('section manifest must bind each source section exactly once')
    stores = {s['id'] for s in content['stores']}
    if any(r['exchange_group'] not in stores for r in refs):
        raise ValueError('unknown store in section binding')
    assets = {m['id']: m for m in modules}
    groups = images['modules']['zone1']['groups']
    used = set(); result = {}
    for store in content['stores']:
        entries = []; first_narrative = True
        for ref in refs:
            if ref['exchange_group'] != store['id']: continue
            section = by_id[ref['section_id']]; group = section.get('source_group')
            kind = section.get('kind', ref.get('kind', 'narrative'))
            if group not in groups or group in used:
                raise ValueError(f'{store["id"]}/{section["id"]}: missing or duplicate image group {group}')
            used.add(group)
            evidence = section.get('section_binding', {})
            if evidence.get('store_id') != store['id'] or not evidence.get('reason'):
                raise ValueError(f'{section["id"]}: missing semantic/store binding evidence')
            if normalize(evidence.get('source_quote')) != normalize(section.get('body')):
                raise ValueError(f'{section["id"]}: source quote differs from section copy')
            if not evidence.get('source_pdf') or not evidence.get('source_pages'):
                raise ValueError(f'{section["id"]}: missing source location')
            is_s1 = kind == 'narrative' and first_narrative
            if kind == 'narrative': first_narrative = False
            asset = assets[ref['module_id']]
            if oriental and is_s1:
                if Path(asset['asset']).name not in {'zone1-oriental-s1-double-landscape.html', 'zone1-oriental-s1-landscape-triple-portrait.html'}:
                    raise ValueError(f'{store["id"]}/{section["id"]}: first narrative requires Oriental S1 asset')
                photos = groups[group]['images']
                expected = ['landscape', 'landscape'] if Path(asset['asset']).name == 'zone1-oriental-s1-double-landscape.html' else ['landscape', 'portrait', 'portrait', 'portrait']
                if sorted(p['orientation'] for p in photos) != sorted(expected):
                    raise ValueError(f'{store["id"]}/{section["id"]}: Oriental S1 photo signature differs from selected asset')
            entries.append({'ref': ref, 'section': section, 'module': asset, 'is_s1': is_s1})
        result[store['id']] = entries
    unused = {k for k,v in groups.items() if v['images']} - used
    if unused: raise ValueError(f'unbound image groups: {sorted(unused)}')
    if content['zone1'].get('unassigned_rows'):
        raise ValueError('unresolved narrative rows remain')
    return result
