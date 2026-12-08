"""Verify the receipt written by the actual poster capture, never regenerate it."""
import hashlib
import json
from pathlib import Path


def export_provenance_errors(html: Path, png: Path, plan: Path) -> list[str]:
    try:
        report = json.loads(Path(str(png) + '.provenance.json').read_text())
        if report.get('version') != 1 or report.get('status') != 'captured' or report.get('selector') != '.poster':
            return ['PNG export provenance has an invalid capture contract']
        errors = []
        for key, expected in [('html', html), ('png', png), ('plan', plan)]:
            record = report.get(key, {})
            if Path(record.get('path', '')).resolve() != expected.resolve():
                errors.append(f'PNG export {key} path differs; re-export')
            elif hashlib.sha256(expected.read_bytes()).hexdigest() != record.get('sha256'):
                errors.append(f'PNG export {key} changed; re-export')
        resources = report.get('resources')
        if not isinstance(resources, list) or not resources:
            errors.append('PNG export resource evidence is missing')
        else:
            for record in resources:
                file = Path(record['path'])
                if hashlib.sha256(file.read_bytes()).hexdigest() != record.get('sha256'):
                    errors.append(f'PNG export resource changed: {file}; re-export')
        return errors
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        return [f'PNG export evidence unavailable: {exc}; use export_poster.cjs to re-export']
