"""Package business-copy normalization and scoped HTML diagnostics."""
from html.parser import HTMLParser


def normalize_business_text(text):
    """Apply to effective display copy, never raw source/evidence or filenames."""
    return text.translate(str.maketrans({'（': '(', '）': ')'}))


class PackageCopyParser(HTMLParser):
    VOID = {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        parent = self.stack[-1] if self.stack else (False, False)
        active = parent[0] or a.get('data-package-role') in {'price-room','benefits','rules'} or bool(a.get('data-package-group'))
        ignored = parent[1] or tag in {'script','style','template'} or 'hidden' in a or a.get('aria-hidden') == 'true'
        if tag not in self.VOID:
            self.stack.append((active, ignored))

    def handle_endtag(self, tag):
        if tag not in self.VOID and self.stack:
            self.stack.pop()

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, text):
        if self.stack and self.stack[-1] == (True, False) and any(c in text for c in '（）'):
            self.errors.append('PACKAGE-ASCII-PARENS-038: 套餐业务文案使用半角(): ' + text.strip()[:100])


def package_copy_errors(html):
    parser = PackageCopyParser()
    parser.feed(html)
    return parser.errors
