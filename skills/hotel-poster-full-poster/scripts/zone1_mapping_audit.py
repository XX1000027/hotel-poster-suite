"""Pre-generation evidence diagnostic, not automatic image/semantic understanding."""
import argparse
import json
import re
from pathlib import Path


def compact(value):
    return re.sub(r'\s+', '', value or '')


def audit_mapping(content, images):
    sections = content.get('zone1', {}).get('sections', [])
    review = content.get('zone1', {}).get('mapping_review', {})
    groups = images.get('modules', {}).get('zone1', {}).get('groups', {})
    issues = []
    def issue(code, message):
        issues.append({'code': code, 'message': message})
    if not sections:
        return {'status': 'not-applicable', 'issues': [], 'semantic_status': 'not-evaluated'}
    used = []
    for section in sections:
        sid = section['id']; group = section.get('source_group')
        used.append(group)
        observation = section.get('image_review', {})
        actual = groups.get(group, {}).get('images', [])
        paths = [x.get('path') for x in actual]
        reviewed = observation.get('image_paths', [])
        if not actual or sorted(reviewed) != sorted(paths):
            issue('PHOTO-REVIEW', f'{sid}: record every actual image path reviewed in its group')
        if not observation.get('subject_summary') or not section.get('source_mapping_reason'):
            issue('MAPPING-REASON', f'{sid}: missing photo subject or text-to-photo reasoning')
        if not section.get('body') and not observation.get('no_copy_reason'):
            issue('EMPTY-COPY', f'{sid}: explain why this photo group has no independent source passage')
    if len(used) != len(set(used)) or set(used) != {k for k,v in groups.items() if v.get('images')}:
        issue('GROUP-COVERAGE', 'Group mapping is missing/duplicated; review non-one-to-one mappings explicitly')
    store_ids = list(dict.fromkeys(s.get('store_id', 'single') for s in sections))
    for store_id in store_ids:
        rows = [s for s in sections if s.get('store_id', 'single') == store_id]
        source = review.get('stores', {}).get(store_id, {})
        whole = source.get('source_text')
        if not whole or not source.get('source_location'):
            issue('SOURCE-WHOLE', f'{store_id}: preserve the independent whole source passage and location')
        elif compact(''.join(s.get('body') or '' for s in rows)) != compact(whole):
            issue('COPY-COVERAGE', f'{store_id}: assigned passages omit, duplicate, reorder or change source copy')
        # Compare against reviewed semantic units, not punctuation or folder counts.
        units = source.get('semantic_units', [])
        if not units:
            issue('SEMANTIC-UNITS', f'{store_id}: review whole-text semantic units before assigning sections')
        else:
            if compact(''.join(u.get('text', '') for u in units)) != compact(whole):
                issue('UNIT-COVERAGE', f'{store_id}: semantic units do not preserve the whole source')
            for row in rows:
                assigned = ''.join(u.get('text', '') for u in units if u.get('section_id') == row['id'])
                if compact(assigned) != compact(row.get('body')):
                    issue('UNIT-MAPPING', f'{row["id"]}: rendered passage differs from reviewed unit assignment')
            if any(u.get('section_id') not in {r['id'] for r in rows} or not u.get('reason') for u in units):
                issue('UNIT-EVIDENCE', f'{store_id}: semantic unit has unknown section or no assignment reason')
        if len(rows) > 1 and rows[0].get('body') and not any(r.get('body') for r in rows[1:]):
            decision = source.get('all_in_s1_review', {})
            if not decision.get('reason') or set(decision.get('compared_groups', [])) != {r.get('source_group') for r in rows}:
                issue('ALL-IN-S1', f'{store_id}: all copy is in S1; compare every photo group before accepting this allocation')
    return {'status': 'needs-review' if issues else 'evidence-consistent', 'issues': issues,
            'semantic_status': 'human-review-required',
            'note': 'Evidence consistency does not prove photographs were viewed or semantic choices are correct. No automatic splitting.'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--content', required=True); p.add_argument('--images', required=True); p.add_argument('--report', required=True)
    a = p.parse_args(); result = audit_mapping(json.loads(Path(a.content).read_text()), json.loads(Path(a.images).read_text()))
    Path(a.report).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(result['status'])
    raise SystemExit(2 if result['issues'] else 0)
