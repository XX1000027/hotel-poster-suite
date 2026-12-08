"""HERO-LAYOUT-FIDELITY-017: check declared overrides, not visual equivalence."""
from pathlib import Path
import json, re
ROOT = Path(__file__).resolve().parents[1]
RULE = 'HERO-LAYOUT-FIDELITY-017'
PHOTO = re.compile(r'(?:^|[ .#\[\"=-])(?:photo|top-shade|bottom-fade|street-top|street-bottom)(?:$|[ .#\]\"=:])')
COLORS = {'color','fill','stroke','stop-color','background-color'}
def validate(plan):
    registry = json.loads((ROOT/'assets/layout-registry.json').read_text())
    paths = set()
    for layout in registry['active']:
        paths.add(str((ROOT/layout['asset']).resolve()))
        paths.update(str((ROOT/v['asset']).resolve()) for v in layout.get('variants',{}).values() if v.get('asset'))
    errors=[]
    for module in plan.get('modules',[]):
        if str(Path(module.get('asset','')).resolve()) not in paths: continue
        for override in module.get('allowed_css_overrides',[]):
            selector=override.get('selector',''); prop=override.get('property','').lower()
            if not selector or not prop:
                errors.append(f'{RULE}: override requires selector and property'); continue
            # Photo-only declarations and scalar colors cannot authorize moving text.
            if PHOTO.search(selector) or prop in COLORS or prop.startswith('--'): continue
            auth=override.get('authorization',{})
            if auth.get('kind')=='user' and str(auth.get('quote','')).strip() and str(auth.get('requested_change','')).strip(): continue
            if auth.get('kind')=='layout-reference':
                ref=(ROOT/str(auth.get('path',''))).resolve(); quote=str(auth.get('quote','')).strip()
                if ref.is_relative_to(ROOT/'references') and ref.is_file() and quote and quote in ref.read_text(): continue
            errors.append(f'{RULE}: {selector} / {prop} changes layout internals; theme/full-poster reason is not authorization. Cite the selected layout reference or an explicit user property change.')
    return errors
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--plan',required=True);a=p.parse_args()
    errors=validate(json.loads(Path(a.plan).read_text()));print(json.dumps({'rule':RULE,'status':'failed' if errors else 'passed','scope':'declared overrides only; DOM and rendered fidelity require source/visual review','errors':errors},ensure_ascii=False,indent=2));raise SystemExit(bool(errors))
