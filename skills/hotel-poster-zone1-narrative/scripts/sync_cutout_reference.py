"""Keep the reference page's embedded guide current without rebuilding its artwork."""
import argparse
import hashlib
import html
from pathlib import Path
import re

def render(text):
    blocks=[]
    for block in text.split('\n\n'):
        if block.startswith('| '):
            rows=[line for line in block.splitlines() if line.strip().startswith('|')]
            parsed=[[cell.strip() for cell in row.strip().strip('|').split('|')] for row in rows]
            body=[]
            for index,cells in enumerate(parsed):
                if all(re.fullmatch(r':?-+:?',cell) for cell in cells): continue
                tag='th' if index==0 else 'td'
                body.append('<tr>'+''.join(f'<{tag}>'+html.escape(cell)+f'</{tag}>' for cell in cells)+'</tr>')
            blocks.append('<table>'+''.join(body)+'</table>')
        elif block.startswith('## '): blocks.append('<h2>'+html.escape(block[3:])+'</h2>')
        elif block.startswith('# '): blocks.append('<h1>'+html.escape(block[2:])+'</h1>')
        else: blocks.append('<p>'+html.escape(block).replace('\n','<br>')+'</p>')
    return ''.join(blocks)

def expected_page(guide,page):
    text=guide.read_text();digest=hashlib.sha256(text.encode()).hexdigest()
    article='<article data-guide-sha256="'+digest+'">'+render(text)+'</article>'
    return re.sub(r'<article\b[^>]*>.*?</article>',lambda _:article,page.read_text(),count=1,flags=re.S)

def sync(guide,page,check=False):
    expected=expected_page(guide,page)
    if check: return expected==page.read_text()
    page.write_text(expected);return True

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    ok=sync(root/'references/cutout-current-guide.md',root/'references/examples/yolo-cutout/index.html',a.check)
    print('PASS: embedded guide current' if ok else 'FAIL: embedded reference guide stale; run sync_cutout_reference.py')
    raise SystemExit(0 if ok else 2)
