"""Materialize explicit source references; never infer approval from output HTML."""
import copy
import json
import re
from pathlib import Path


def resolve_source(contract, pointer):
    if not isinstance(pointer, str) or not pointer.startswith('/'):
        raise ValueError('source_ref must be an explicit JSON pointer')
    value = contract
    for token in pointer[1:].split('/'):
        key = token.replace('~1', '/').replace('~0', '~')
        if isinstance(value, list):
            if not key.isdecimal(): raise ValueError('array source_ref requires a nonnegative index')
            value = value[int(key)]
        else:
            value = value[key]
    return copy.deepcopy(value)


def package_source(plan, module_id):
    """Renderer entry: same contract reference that freeze consumes."""
    module = next(m for m in plan['modules'] if m['id'] == module_id)
    route = module['package_route']
    if 'source_facts_ref' not in route:
        return copy.deepcopy(route['source_facts_v2'])
    contract = json.loads(Path(plan['content_contract']).read_text())
    return resolve_source(contract, route['source_facts_ref'])


def package_price_rows(facts):
    """Lossless room/price relationships, in declared group and reference order."""
    rows = []
    for group in facts['package_groups']:
        prices = {p['id']: p for p in group['prices']}
        if len(prices) != len(group['prices']): raise ValueError('duplicate price ids')
        for room in group['room_groups']:
            for ref in room['price_refs']:
                rows.append({'group_id': group['id'], 'room_group_id': room['id'],
                             'price_id': ref, 'rooms': copy.deepcopy(room['rooms']),
                             'label': prices[ref]['label']})
    return rows


def synchronize_sources(plan, image_package):
    """All-or-nothing in-memory sync before existing preflight/freeze checks."""
    candidate = copy.deepcopy(plan)
    try:
        needs_contract = any('source_facts_ref' in m.get('package_route', {}) for m in candidate.get('modules', []))
        cfg = candidate.get('integrity_contract', {})
        needs_contract |= any('source_ref' in f for f in cfg.get('numeric_fields', []))
        contract = json.loads(Path(candidate['content_contract']).read_text()) if needs_contract else {}
        for module in candidate.get('modules', []):
            route = module.get('package_route', {})
            if 'source_facts_ref' in route:
                facts = resolve_source(contract, route['source_facts_ref'])
                if not isinstance(facts, dict): raise ValueError('package source must be an object')
                route['source_facts_v2'] = facts
        for field in cfg.get('numeric_fields', []):
            if 'source_ref' not in field: continue
            value = resolve_source(contract, field['source_ref'])
            if isinstance(value, (dict, list, bool)) or value is None:
                raise ValueError('numeric source must be a scalar')
            if field.get('source_extract') == 'amount-yuan':
                amounts = re.findall(r'(\d+(?:\.\d+)?)元', str(value))
                if len(amounts) != 1: raise ValueError('amount-yuan requires one unambiguous yuan amount')
                value = amounts[0]
            elif field.get('source_extract') not in (None, 'exact'):
                raise ValueError('unsupported numeric source_extract')
            field['value'] = str(value)
        if cfg.get('image_assignments_source') == 'image-package':
            if not isinstance(image_package.get('modules'), dict) or not image_package['modules']:
                raise ValueError('image-package modules are missing; cannot rebuild ownership')
            # Retain explicit non-package resources (logos etc.). Never infer
            # ownership from HTML or broaden ownership to an entire directory.
            explicit = cfg.get('image_assignments_external', [])
            if not isinstance(explicit, list): raise ValueError('external assignments must be a list')
            owners = {}
            source = Path(image_package.get('source', '.'))
            for module, data in image_package.get('modules', {}).items():
                for group in data.get('groups', {}).values():
                    for image in group.get('images', []):
                        file = Path(image['path']).expanduser()
                        file = (file if file.is_absolute() else source / file).resolve()
                        if str(file) in owners and owners[str(file)] != module:
                            raise ValueError(f'image assigned to multiple modules: {file}')
                        owners[str(file)] = module
            generated = [{'root': p, 'module': m} for p, m in owners.items()]
            if not generated:
                raise ValueError('image-package has no mapped images; cannot rebuild ownership')
            for entry in explicit:
                if any(entry['root'] in item['root'] or item['root'] in entry['root'] for item in generated):
                    raise ValueError('external image ownership overlaps the image package')
            cfg['image_assignments'] = generated + copy.deepcopy(explicit)
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
        return [f'source synchronization failed: {exc}']
    plan.clear()
    plan.update(candidate)
    return []
