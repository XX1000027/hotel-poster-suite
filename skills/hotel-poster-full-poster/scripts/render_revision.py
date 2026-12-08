"""Keep render chronology stable across narrowly defined metadata-only freezes."""
import copy
import hashlib
import json
from pathlib import Path


def requirements_digest(plan):
    value = copy.deepcopy(plan)
    for key in ('render_revision', 'frozen_at_ns', 'status', 'preflight_result',
                'content_contract', 'content_contract_sha256'):
        value.pop(key, None)
    # Provenance labels do not change copy. Actual source literals stay protected.
    value.get('integrity_contract', {}).pop('content_provenance', None)
    # Field-specific OCR review is validation evidence, not a render input.
    # The OCR validator still verifies its image/text binding on every run.
    value.get('hero_bitmap_ocr', {}).pop('human_reviews', None)
    content = json.loads(Path(plan['content_contract']).read_text())
    for key in ('source', 'user_updates', 'user_revision'):
        content.pop(key, None)
    value['effective_content'] = content
    # Include the actual image inputs, not just the path to their inventory.
    package = json.loads(Path(plan['image_package']).read_text())
    value['image_inventory'] = package
    files = {}
    for module in package.get('modules', {}).values():
        for group in module.get('groups', {}).values():
            for image in group.get('images', []):
                path = Path(image.get('path') or image['relative_path']).expanduser()
                if not path.is_absolute():
                    path = Path(package.get('source', '')) / path
                files[str(path.resolve())] = hashlib.sha256(path.read_bytes()).hexdigest()
    value['image_bytes'] = files
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def freeze_render_revision(plan, now_ns):
    digest = requirements_digest(plan)
    old = plan.get('render_revision') or {}
    old_time = old.get('required_after_ns')
    unchanged = (old.get('version') == 1 and old.get('requirements_sha256') == digest
                 and type(old_time) is int and 0 < old_time <= now_ns)
    plan['render_revision'] = {'version': 1, 'requirements_sha256': digest,
                              'required_after_ns': old_time if unchanged else now_ns}


def render_order_errors(plan, html_mtime_ns):
    stamp = plan.get('render_revision')
    required = int(plan.get('frozen_at_ns', 0))
    if stamp is not None:
        if (not isinstance(stamp, dict) or stamp.get('version') != 1
                or type(stamp.get('required_after_ns')) is not int
                or not 0 < stamp['required_after_ns'] <= required
                or stamp.get('requirements_sha256') != requirements_digest(plan)):
            return ['Render requirements changed or revision is invalid; freeze again before validation']
        required = stamp['required_after_ns']
    if html_mtime_ns < required:
        return ['HTML predates the last frozen render requirements; metadata-only refreezes do not require a new HTML']
    return []
