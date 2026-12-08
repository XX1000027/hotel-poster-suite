"""Plan identical policy rows without changing price/benefit ownership.

Input: [{sku_id, rules:[{key,value,condition}]}]. Source text stays verbatim.
Unknown rules/conditions must be resolved upstream; no inference from price count.
"""
import json

def merge_rules(skus):
    ids=[s['sku_id'] for s in skus]
    if len(set(ids))!=len(ids):
        raise ValueError('duplicate sku_id')
    rows={}
    for sku in skus:
        if not isinstance(sku.get('rules'),list):
            raise ValueError('unresolved rules')
        seen=set()
        for rule in sku['rules']:
            if not all(k in rule for k in ('key','value','condition')):
                raise ValueError('rule needs exact key, value and confirmed condition')
            signature=json.dumps(rule,sort_keys=True,ensure_ascii=False)
            if signature in seen:
                raise ValueError('duplicate source rule')
            seen.add(signature)
            row=rows.setdefault(signature,{'rule':dict(rule),'sku_refs':[]})
            row['sku_refs'].append(sku['sku_id'])
    return list(rows.values())

def validate_rule_coverage(source_skus,rendered_rows):
    expected=merge_rules(source_skus)
    def canonical(row):
        return json.dumps({'rule':row['rule'],'sku_refs':sorted(row['sku_refs'])},sort_keys=True,ensure_ascii=False)
    # Duplicate common rows, lost private rules and over-broad scopes all fail.
    return sorted(map(canonical,expected))==sorted(map(canonical,rendered_rows))
