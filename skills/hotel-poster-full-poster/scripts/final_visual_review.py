"""Final composed-page review freshness; does not automate visual judgment."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlparse
from hero_subject_review import validate_review

RULE='FP-FINAL-VISUAL-REVIEW-035'
CHECKS={
 'zone1':('crop_decision','contour_integrity','source_copy','opener_highlights','connectors','body_photo_flow','contrast'),
 'package':('copy_complete','block_center','internal_left_align','benefit_wrap','overflow'),
}
VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}

class ModuleParser(HTMLParser):
    def __init__(self,module):
        super().__init__(convert_charrefs=False);self.module=module;self.depth=0;self.parts=[];self.images=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if self.depth or a.get('data-copy-module')==self.module:
            self.parts.append(self.get_starttag_text())
            if a.get('src'): self.images.append(a['src'])
            if tag not in VOID:self.depth+=1
    def handle_startendtag(self,tag,attrs):
        before=self.depth;self.handle_starttag(tag,attrs);self.depth=before
    def handle_endtag(self,tag):
        if self.depth:
            self.parts.append('</'+tag+'>');self.depth-=1
    def handle_data(self,text):
        if self.depth:self.parts.append(text)
    def handle_entityref(self,name):
        if self.depth:self.parts.append('&'+name+';')
    def handle_charref(self,name):
        if self.depth:self.parts.append('&#'+name+';')

def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def module_hash(html,module):
    path=Path(html);text=path.read_text();parser=ModuleParser(module);parser.feed(text)
    if not parser.parts:raise ValueError('module not found: '+module)
    tokens=r'zone1|z1-|cutout|opener|heading__|Modern|modern-content|section-title' if module=='zone1' else r'package|benefit|room-block|price-row|card__|Modern|section-title'
    styles=[rule for style in re.findall(r'<style[^>]*>(.*?)</style>',text,re.S)
            for rule in re.findall(r'[^{}]+\{[^{}]*\}',style)
            if re.search(tokens,rule) or ':root' in rule or '@font-face' in rule]
    scripts=[s for s in re.findall(r'<script[^>]*>(.*?)</script>',text,re.S) if re.search(tokens,s)]
    resources=[]
    for uri in parser.images:
        if uri.startswith('file:'):file=Path(unquote(urlparse(uri).path))
        elif '://' not in uri and not uri.startswith('data:'):file=path.parent/unquote(uri)
        else:continue
        resources.append((str(file),digest(file)))
    # Shared stylesheet/runtime files can change without modifying inline markup.
    for uri in re.findall(r'(?:href|src)=["\'](file:[^"\']+\.(?:css|js))["\']',text):
        if re.search(tokens,uri):
            file=Path(unquote(urlparse(uri).path));resources.append((str(file),digest(file)))
    return hashlib.sha256(json.dumps([parser.parts,styles,scripts,resources],ensure_ascii=False).encode()).hexdigest()

def validate_final(plan,html):
    errors=[]
    if plan.get('preflight',{}).get('hero_html'):
        errors.extend(validate_review(plan,html))
        final=plan.get('hero_photo_review',{}).get('final',{})
        if not final.get('height_review'):errors.append(RULE+': Hero final height versus current user agreement not reviewed')
    records=plan.get('final_visual_review',{})
    for module,checks in CHECKS.items():
        if module=='package' and 'modern-package-c' not in Path(html).read_text():continue
        try:current=module_hash(html,module)
        except ValueError:continue
        except OSError as e:errors.append(RULE+': '+str(e));continue
        r=records.get(module,{})
        if r.get('status')!='reviewed':errors.append(RULE+': '+module+' final visual review incomplete')
        if r.get('module_sha256')!=current:errors.append(RULE+': '+module+' changed since visual review')
        for check in checks:
            if not r.get('observations',{}).get(check):errors.append(RULE+': '+module+' missing '+check)
        try:
            if digest(r['evidence_path'])!=r.get('evidence_sha256'):errors.append(RULE+': '+module+' preview evidence stale')
        except (KeyError,OSError,TypeError):errors.append(RULE+': '+module+' viewed evidence missing')
    return errors

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan',required=True);p.add_argument('--html',required=True);p.add_argument('--fingerprints',action='store_true');a=p.parse_args()
    plan=json.loads(Path(a.plan).read_text())
    if a.fingerprints:
        out={}
        for module in CHECKS:
            try:out[module]=module_hash(a.html,module)
            except ValueError:pass
        print(json.dumps(out));raise SystemExit()
    errors=validate_final(plan,a.html);print('\n'.join(errors) if errors else RULE+': evidence current; visual judgments remain human-reviewed');raise SystemExit(2 if errors else 0)
