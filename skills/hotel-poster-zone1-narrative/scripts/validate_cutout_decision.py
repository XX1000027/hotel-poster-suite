"""Validate declared decisions, not segmentation quality or visual fidelity."""
import argparse
import json
from pathlib import Path

def validate(plan):
    r = plan.get('zone1_cutout', {})
    errors = []
    decision = r.get('decision')
    if decision == 'cutout':
        if not r.get('processed') or not Path(r['processed']).is_file():
            errors.append('cutout requires an existing processed image')
    elif decision == 'preserve-background':
        if not str(r.get('user_confirmation', '')).strip():
            errors.append('preserving background requires explicit user confirmation')
    else:
        errors.append('cutout decision unresolved; pending is not complete')
    for key in ('reason', 'bottom_crop_review', 'composition_review'):
        if not str(r.get(key, '')).strip():
            errors.append('missing ' + key)
    return errors

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--plan', required=True)
    errors = validate(json.loads(Path(p.parse_args().plan).read_text()))
    print(json.dumps({'rule':'ZONE1-CUTOUT-DEFAULT-028', 'status':'failed' if errors else 'passed', 'errors':errors}, ensure_ascii=False))
    raise SystemExit(bool(errors))
