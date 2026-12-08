"""Validate human Hero review evidence, not the truth of visual recognition."""
import argparse
import hashlib
import json
import pathlib
import re
from html.parser import HTMLParser

RULE = 'HERO-SUBJECT-REVIEW-018'
ROLES = ('logo', 'title', 'price', 'location', 'highlights', 'decoration')

def file_hash(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()

class _HeroFragment(HTMLParser):
    """Capture the actual marked Hero, including nested same-name containers."""
    VOID = {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.depth = 0
        self.fragments = []
        self.current = []
    def handle_starttag(self, tag, attrs):
        if not self.depth and 'data-html-hero-layout' in dict(attrs):
            self.depth = 1
            self.current = [self.get_starttag_text()]
        elif self.depth:
            self.current.append(self.get_starttag_text())
            if tag not in self.VOID: self.depth += 1
    def handle_startendtag(self, tag, attrs):
        if self.depth: self.current.append(self.get_starttag_text())
    def handle_endtag(self, tag):
        if self.depth and tag not in self.VOID:
            self.current.append('</'+tag+'>')
            self.depth -= 1
            if not self.depth: self.fragments.append(''.join(self.current))
    def handle_data(self, data):
        if self.depth: self.current.append(data)
    def handle_entityref(self, name):
        self.handle_data('&'+name+';')
    def handle_charref(self, name):
        self.handle_data('&#'+name+';')

def hero_hash(html):
    text = pathlib.Path(html).read_text()
    parser = _HeroFragment(); parser.feed(text)
    if len(parser.fragments) != 1 or parser.depth:
        raise ValueError('HTML Hero section not found')
    styles = '\n'.join(rule for style in re.findall(r'<style[^>]*>(.*?)</style>', text, re.S)
                       for rule in re.findall(r'[^{}]+\{[^{}]*\}', style)
                       if re.search(r'hero|Hero', rule))
    return hashlib.sha256((parser.fragments[0] + styles).encode()).hexdigest()

def plan_hash(plan):
    data = {'hero': plan.get('preflight', {}).get('hero_html'),
            'modules': [m for m in plan.get('modules', []) if str(m.get('id','')).startswith('hero')]}
    # Freeze-derived caches must not invalidate the reviewed intended geometry.
    clean = [{k:v for k,v in m.items() if k not in ('frozen_css','asset_sha256','linked_asset_sha256')}
             for m in data['modules']]
    data['modules'] = clean
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def validate_review(plan, html=None):
    config = plan.get('preflight', {}).get('hero_html', {})
    if not config:
        return []
    r = plan.get('hero_photo_review', {})
    errors = []
    def fail(msg): errors.append(f'{RULE}: {msg}')
    for name in ('source', 'reference'):
        item = r.get(name, {})
        try:
            if file_hash(item['path']) != item.get('sha256'): fail(name + ' evidence is stale')
        except (KeyError, OSError, TypeError): fail(name + ' viewed file and SHA-256 required')
        if not item.get('observations'): fail(name + ' actual visual observations required')
    if r.get('layout_id') != config.get('layout_id'): fail('review is for a different layout')
    if r.get('plan_sha256') != plan_hash(plan): fail('layout/fit/override changed; repeat subject review')
    if r.get('preflight_status') != 'reviewed': fail('subject review required before asset reuse')
    subjects = r.get('subjects', [])
    if not subjects and not r.get('no_architecture_reason'): fail('identify buildings/roofs/pool, or explain no architecture')
    for s in subjects:
        box = s.get('source_bbox_percent', [])
        if len(box)!=4 or not all(isinstance(v,(int,float)) for v in box) or not (0<=box[0]<box[2]<=100 and 0<=box[1]<box[3]<=100):
            fail('subject requires source bbox [left,top,right,bottom] in percent')
        if not s.get('protection_reason'): fail('subject protection reason missing')
    for role in ROLES:
        item = r.get('elements', {}).get(role, {})
        if item.get('present') is False:
            if not item.get('reason'): fail(role + ' absence requires explanation')
        elif not all(item.get(k) for k in ('subject_relation','contrast','reference_style')):
            fail(role + ' needs subject relation, local contrast and reference style review')
    if not all(r.get('photo_fit', {}).get(k) is not None for k in ('canvas','image_box','outpaint_reason')):
        fail('record canvas, image box and expand/crop decision')
    if html:
        final = r.get('final', {})
        if final.get('status') != 'reviewed': fail('final original-size visual review incomplete')
        try:
            if final.get('hero_sha256') != hero_hash(html): fail('render changed since final review')
            if file_hash(final['evidence_path']) != final.get('evidence_sha256'): fail('final preview evidence stale')
        except (KeyError,OSError,ValueError,TypeError): fail('final preview evidence and current Hero fingerprint required')
        if not final.get('observations'): fail('final actual observations required')
    return errors

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--plan',required=True);parser.add_argument('--html');parser.add_argument('--fingerprints',action='store_true')
    a=parser.parse_args();p=json.loads(pathlib.Path(a.plan).read_text())
    if a.fingerprints:
        print(json.dumps({'plan_sha256':plan_hash(p),'hero_sha256':hero_hash(a.html) if a.html else None}))
    else:
        errors=validate_review(p,a.html)
        print('\n'.join(errors) if errors else RULE+': evidence current (human visual judgment is not machine verified)')
        raise SystemExit(2 if errors else 0)
