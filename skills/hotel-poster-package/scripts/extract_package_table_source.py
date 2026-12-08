"""Read two-column wireframe cells in row order, not label text coordinates."""
import json
import logging
import re
import sys
import unicodedata


def canonical_text(value):
    # PDF font encodings may use compatibility radicals and a two-em dash.
    text = ''.join(unicodedata.normalize('NFKC', char) if '\u2e80' <= char <= '\u2fff' or '\uf900' <= char <= '\ufaff' else char for char in (value or ''))
    return text.translate(str.maketrans({'⻝': '食', '⻋': '车', '⻔': '门', '⻄': '西'})).replace('\u2e3a', '——')


def extract(path):
    import pdfplumber
    logging.getLogger('pdfminer').setLevel(logging.ERROR)
    chunks, recognized = [], set()
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                labels = [re.sub(r'\s+', '', canonical_text(row[0])) for row in table if row]
                # Ignore unrelated tables, while preserving continuation rows.
                if not any(re.search(r'套餐sku\d+|共同权益or单店权益|使用政策', label, re.I) for label in labels):
                    continue
                for row in table:
                    if len(row) != 2:
                        raise ValueError('package source table must have an unambiguous label/content column pair')
                    label = re.sub(r'\s+', '', canonical_text(row[0]))
                    content = canonical_text(row[1]).strip()
                    # A bare full-line stay/amount in an SKU content cell is
                    # already an explicit price; expose the semantic field label
                    # expected by the independent relationship validator.
                    if re.match(r'套餐sku\d+', label, re.I):
                        lines = content.splitlines()
                        # Compact SKU cells carry the room list before one or
                        # more stay/amount pairs, without explicit field labels.
                        # Accept only a complete, unambiguous suffix; unrelated
                        # digits and policy prose must not become sale prices.
                        compact = re.fullmatch(r'([^\n：:]+房)\s+((?:\d+\s*晚\s*\d+\s*(?:元(?:起)?)?\s*)+)', content)
                        if compact:
                            content = '房型：' + compact.group(1).strip() + '\n价格：' + compact.group(2).strip()
                            lines = content.splitlines()
                        if lines and re.fullmatch(r'\d+\s*晚\s*\d+\s*元(?:起)?', lines[0].strip()):
                            lines[0] = '价格：' + lines[0].strip()
                            content = '\n'.join(lines)

                    if label:
                        chunks.append(label)
                    elif content and not chunks:
                        raise ValueError('orphan table continuation has no owning source row')
                    if content:
                        chunks.append(content)
                    for marker in ('共同权益or单店权益', '使用政策'):
                        if marker in label:
                            if marker in recognized:
                                raise ValueError('multiple package source regions require explicit disambiguation: ' + marker)
                            recognized.add(marker)
    if not chunks:
        raise ValueError('cannot identify a package wireframe table; do not infer cell ownership from plain-text order')
    return '\n'.join(chunks) + '\n'


if __name__ == '__main__':
    try:
        print(json.dumps({'text': extract(sys.argv[1])}, ensure_ascii=False))
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)
