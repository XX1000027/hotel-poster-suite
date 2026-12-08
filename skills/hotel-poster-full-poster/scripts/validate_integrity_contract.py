#!/usr/bin/env python3
"""Fail-closed v2 full-poster data-integrity checks (source HTML, not runtime DOM)."""
from __future__ import annotations

import argparse, json, pathlib, re, sys, time
from html.parser import HTMLParser
from urllib.parse import unquote

ALLOWED_SOURCES = {"user-current-turn", "revision-workbook", "wireframe-pdf", "user-confirmed"}
NOTICE_DEFAULT_RULE = 'NOTICE-REQUIRED-REFUND-TAIL-005'

def required_default_copy(module, spec):
    """Resolve rule references, never trust plan-supplied default wording."""
    if module != 'notice' or NOTICE_DEFAULT_RULE not in spec.get('required_default_rules', []):
        return ''
    path = pathlib.Path(__file__).resolve().parents[2] / 'hotel-poster-notice/references/gate-contract.json'
    rules = json.loads(path.read_text(encoding='utf-8'))['rules']
    return next(rule['assert']['required_content'] for rule in rules if rule['id'] == NOTICE_DEFAULT_RULE)

def bind_required_notice_default(plan):
    notice = (plan.get('integrity_contract', {}).get('module_copy_contract') or {}).get('notice')
    if isinstance(notice, dict):
        notice['required_default_rules'] = [NOTICE_DEFAULT_RULE]

def compact_copy(value):
    return re.sub(r"[\s\u200b\ufeff]+", "", str(value)).replace("（", "(").replace("）", ")")

def zone1_side_copy_plan_errors(plan, content):
    """Validate evidence for this selected layout, never impose it on others."""
    selected = [m for m in plan.get('modules', []) if str(m.get('id', '')).startswith('zone1-') and pathlib.Path(str(m.get('asset', ''))).name in {'zone1-oriental-s1-double-landscape.html', 'zone1-oriental-s1-landscape-triple-portrait.html'}]
    labels = ((plan.get('integrity_contract') or {}).get('module_copy_contract') or {}).get('zone1', {}).get('semantic_side_labels', [])
    errors = []
    for module in selected:
        sid = module.get('section_id')
        entries = [entry for entry in labels if entry.get('section_id') == sid]
        if len(entries) != 2 or {e.get('side') for e in entries} != {'left', 'right'}:
            errors.append(f'Zone1 {sid}: semantic_side_labels requires left/right source-bound labels'); continue
        section = next((s for s in content.get('zone1', {}).get('sections', []) if s.get('id') == sid), {})
        store = content.get('store') or content.get('opener') or {}
        sources = [section.get('title'), section.get('body'), store.get('name', store.get('hotel_name')), store.get('address')]
        hotel = compact_copy(store.get('name', store.get('hotel_name', '')))
        words = [compact_copy(e.get('text', '')) for e in entries]
        if hotel and all(w and w in hotel for w in words):
            errors.append(f'Zone1 {sid}: side labels must not split/repeat the hotel name')
        for entry, word in zip(entries, words):
            quote = compact_copy(entry.get('source_quote', ''))
            if not re.fullmatch(r'[\u4e00-\u9fff]{2}', word) or word in {'左侧', '右侧'}:
                errors.append(f'Zone1 {sid}: side label must be a two-character semantic phrase: {word!r}')
            if not quote or not any(quote in compact_copy(s) for s in sources if s):
                errors.append(f'Zone1 {sid}: side label {word!r} has no quote from its section or location context')
            if not str(entry.get('reason', '')).strip():
                errors.append(f'Zone1 {sid}: side label {word!r} requires its semantic derivation reason')
    return errors

class Scan(HTMLParser):
    def __init__(self):
        super().__init__(); self.attrs=[]
    def handle_starttag(self, tag, attrs): self.attrs.append(dict(attrs))

class ModuleCopyScan(HTMLParser):
    VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
    def __init__(self):
        super().__init__(convert_charrefs=True); self.depth=0; self.stack=[]; self.copy={}; self.duplicates=set(); self.skip=0
        self.recipe_depth=None; self.atomic=None; self.recipe_id=None; self.side=None
        self.semantic_fragments=set(); self.side_labels=[]
        self.notice_content=None; self.notice_contents=[]
    def handle_starttag(self,tag,attrs):
        values=dict(attrs); module=values.get('data-copy-module')
        if module:
            if module in self.copy: self.duplicates.add(module)
            self.copy.setdefault(module,[]); self.stack.append((module,self.depth))
        if values.get('data-zone1-recipe') in {'oriental-s1-double-landscape', 'oriental-s1-landscape-triple-portrait'}:
            self.recipe_depth=self.depth; self.recipe_id=values.get('data-zone1-section-id')
        if self.recipe_depth is not None:
            if 'side--left' in values.get('class', '').split(): self.side='left'
            if 'side--right' in values.get('class', '').split(): self.side='right'
        if self.recipe_depth is not None and 'side__title' in values.get('class', '').split():
            self.atomic=(self.depth, [])
        if self.stack and self.stack[-1][0]=='notice' and 'content' in values.get('class','').split():
            self.notice_content=(self.depth, len(self.copy['notice']))
        if self.skip or tag in {'head','style','script','template'} or 'hidden' in values or values.get('aria-hidden')=='true' or values.get('data-module-title') is not None:
            if tag not in self.VOID: self.skip+=1
        if tag not in self.VOID: self.depth+=1
    def handle_endtag(self,tag):
        if tag in self.VOID:return
        self.depth-=1
        if self.notice_content and self.notice_content[0]==self.depth:
            self.notice_contents.append((self.notice_content[1],len(self.copy['notice'])))
            self.notice_content=None
        if self.atomic and self.atomic[0] == self.depth:
            if self.stack:
                module=self.stack[-1][0]; word=''.join(self.atomic[1])
                self.semantic_fragments.add((module,len(self.copy[module])))
                self.copy[module].append(word)
                self.side_labels.append({'module':module,'section_id':self.recipe_id,'side':self.side,'text':word})
            self.atomic=None
        if self.recipe_depth == self.depth: self.recipe_depth=None
        if self.skip:self.skip-=1
        while self.stack and self.stack[-1][1]==self.depth:self.stack.pop()
    def handle_data(self,data):
        if not self.skip and self.stack and data.strip():
            if self.atomic: self.atomic[1].append(data.strip())
            else: self.copy[self.stack[-1][0]].append(data.strip())

def validate_module_copy_contract(module_copy, html):
    errors=[]
    if not isinstance(module_copy,dict) or not module_copy:
        return ['module_copy_contract is required and must bind visible copy to its PDF module']
    copy_scan=ModuleCopyScan(); copy_scan.feed(html)
    if copy_scan.duplicates: errors.append(f'data-copy-module roots must be unique: {sorted(copy_scan.duplicates)}')
    expected=set(module_copy); actual=set(copy_scan.copy)
    if expected != actual: errors.append(f'module_copy_contract roots differ from HTML: expected={sorted(expected)}, actual={sorted(actual)}')
    for module,spec in module_copy.items():
        if not isinstance(spec,dict) or not isinstance(spec.get('source_literals'),list) or not spec.get('source_literals'):
            errors.append(f'module_copy_contract.{module}.source_literals must be a non-empty list'); continue
        source=compact_copy(''.join(str(x) for x in spec['source_literals']))
        structural={compact_copy(x) for x in spec.get('structural_literals',[])}
        default=compact_copy(required_default_copy(module,spec))
        default_indices=set()
        for start,end in copy_scan.notice_contents if module=='notice' and default else []:
            whole=compact_copy(''.join(copy_scan.copy[module][start:end]))
            remainder=whole.replace(default,'',1)
            if default in whole and (not remainder or remainder in source):
                default_indices.update(range(start,end))
        semantic={compact_copy(x.get('text', '')) for x in spec.get('semantic_side_labels', []) if x.get('source_quote') and x.get('reason')}
        for index,fragment in enumerate(copy_scan.copy.get(module,[])):
            value=compact_copy(fragment)
            semantic_match=(module,index) in copy_scan.semantic_fragments and value in semantic
            if value and index not in default_indices and value not in structural and not semantic_match and value not in source:
                errors.append(f'{module} visible copy is not sourced from the corresponding PDF module: {fragment!r}')
        for label in (x for x in copy_scan.side_labels if x['module']==module):
            matching=[x for x in spec.get('semantic_side_labels',[]) if x.get('section_id')==label['section_id'] and x.get('side')==label['side'] and compact_copy(x.get('text',''))==compact_copy(label['text'])]
            if not re.fullmatch(r'[\u4e00-\u9fff]{2}',compact_copy(label['text'])) or len(matching)!=1:
                errors.append(f"{module} side label does not match its two-character source-bound selection: {label}")
    return errors

def fail(errors, text): errors.append(text)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--plan', type=pathlib.Path, required=True)
    ap.add_argument('--html', type=pathlib.Path, required=True)
    ap.add_argument('--report', type=pathlib.Path, required=True)
    args=ap.parse_args()
    plan=json.loads(args.plan.read_text(encoding='utf-8')); html=args.html.read_text(encoding='utf-8')
    cfg=plan.get('integrity_contract'); errors=[]; checks=[]
    if plan.get('version') != 2: fail(errors, 'v2 integrity contract requires plan.version=2')
    if not isinstance(cfg, dict): fail(errors, 'integrity_contract is required for v2 plans'); cfg={}
    priority=cfg.get('source_priority')
    if priority != ['user-current-turn','revision-workbook','wireframe-pdf']:
        fail(errors, 'source_priority must be user-current-turn > revision-workbook > wireframe-pdf')
    provenance=cfg.get('content_provenance')
    if not isinstance(provenance, dict) or not provenance:
        fail(errors, 'content_provenance must name the source of every visible content family')
    elif any(value not in ALLOWED_SOURCES for value in provenance.values()):
        fail(errors, 'content_provenance contains an unsupported source; old HTML is never a source')
    else: checks.append('source priority and content provenance')
    module_copy_errors=validate_module_copy_contract(cfg.get('module_copy_contract'),html)
    content_path=pathlib.Path(str(plan.get('content_contract','')))
    content=json.loads(content_path.read_text(encoding='utf-8')) if content_path.is_file() else {}
    errors.extend(zone1_side_copy_plan_errors(plan,content))
    errors.extend(module_copy_errors)
    if not module_copy_errors: checks.append('module-scoped visible copy provenance')
    title=cfg.get('title_structure', {})
    for key in ('artistic_name','lodging_type_suffix','store_suffix','hero_display_name','store_display_name'):
        if key not in title or (key in {'artistic_name','hero_display_name','store_display_name'} and not str(title[key]).strip()): fail(errors, f'title_structure.{key} is required')
    if title:
        forbidden=str(title.get('lodging_type_suffix',''))
        if forbidden and forbidden in str(title.get('hero_display_name','')) and not title.get('retain_full_name_authorization'):
            fail(errors, 'Hero display name contains the lodging-type suffix')
        if str(title.get('store_display_name','')) not in html:
            fail(errors, 'full store display name is absent from source HTML')
        checks.append('structured title fields')
    title_policy=cfg.get('module_title_policy')
    if not isinstance(title_policy,dict) or set(title_policy) != {'fixed','dynamic'}:
        fail(errors, 'module_title_policy must separate fixed and dynamic module titles')
    else:
        for module, copy in title_policy['fixed'].items():
            if f'data-module-title="{module}"' not in html or str(copy) not in html:
                fail(errors, f'fixed module title {module} is absent or differs in source HTML')
        for module, source_key in title_policy['dynamic'].items():
            if f'data-module-title="{module}"' not in html or not str(source_key).strip():
                fail(errors, f'dynamic module title {module} lacks an explicit content-contract source key')
        checks.append('fixed versus dynamic module-title policy')
    if re.search(r"(?:textContent|innerText|innerHTML)\s*=|setAttribute\s*\(", html):
        fail(errors, 'formal poster source may not mutate copy or layout markers through runtime JavaScript')
    scan=Scan(); scan.feed(html)
    zone2=cfg.get('zone2_layouts')
    if not isinstance(zone2, list) or (not zone2 and not cfg.get('zone2_omission_reason')): fail(errors, 'zone2_layouts must declare every selected layout and its padding')
    else:
        declared={str(x.get('layout_id')) for x in zone2 if isinstance(x,dict)}
        actual={a.get('data-zone2-layout') for a in scan.attrs if a.get('data-zone2-layout')}
        if declared != actual: fail(errors, f'Zone2 layout declarations do not equal static DOM markers: declared={declared}, actual={actual}')
        for item in zone2:
            if not isinstance(item,dict) or item.get('padding_px') is None or len(item.get('padding_px',[])) != 4:
                fail(errors, 'every zone2 layout needs a four-value padding_px contract')
        checks.append('static Zone2 markers and padding contracts')
    numeric=cfg.get('numeric_fields')
    if not isinstance(numeric,list) or not numeric: fail(errors, 'numeric_fields must bind every revised price/phone/surcharge field')
    else:
        for item in numeric:
            field=str(item.get('id','')); value=str(item.get('value',''))
            if not field or not value or not re.search(rf'data-field-id=["\']{re.escape(field)}["\'][^>]*>.*?{re.escape(value)}', html, re.S):
                fail(errors, f'numeric field {field!r} is not statically bound to its exact value')
        checks.append('static numeric field bindings')
    assignments=cfg.get('image_assignments')
    if not isinstance(assignments,list) or not assignments: fail(errors, 'image_assignments must declare source-image ownership')
    else:
        paths=[str(x.get('root','')) for x in assignments]
        if len(paths) != len(set(paths)): fail(errors, 'image_assignments duplicate an ownership root')
        used=re.findall(r"src=['\"]([^'\"]+\.(?:png|jpe?g|webp|svg))", html, re.I)
        used += re.findall(r"url\(['\"]?([^'\")]+\.(?:png|jpe?g|webp|svg))", html, re.I)
        used += re.findall(r'(?:xlink:)?href=[\"\']([^\"\']+\.(?:png|jpe?g|webp|svg))', html, re.I)
        used=list(dict.fromkeys(unquote(source) for source in used))
        for item in assignments:
            path=str(item.get('root',''))
            if not path or not item.get('module') or not any(path in source for source in used): fail(errors, f'image assignment is missing from source HTML: {path}')
        for source in used:
            owners=[item for item in assignments if str(item.get('root','')) in source]
            if len(owners) != 1: fail(errors, f'image has no unique module owner: {source}')
        checks.append('image uniqueness and ownership')
    for module in plan.get('modules',[]):
        seen=set()
        for override in module.get('allowed_css_overrides',[]) or []:
            selector=str(override.get('selector','')).strip(); prop=str(override.get('property','')).strip()
            if ((',' in selector and not override.get('legacy_group')) or selector in {'*','* *'} or (selector,prop) in seen):
                fail(errors, f"{module.get('id')}: every CSS override must name one unique selector/property")
            seen.add((selector,prop))
    checks.append('narrow CSS overrides')
    report={'version':1,'status':'passed' if not errors else 'failed','plan':str(args.plan),'html':str(args.html),'checks':checks,'errors':errors,'validated_at_ns':time.time_ns()}
    args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for error in errors: print('[FAIL] '+error,file=sys.stderr)
    return 0 if not errors else 2
if __name__=='__main__': raise SystemExit(main())
