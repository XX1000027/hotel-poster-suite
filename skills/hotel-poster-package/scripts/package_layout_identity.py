"""Identify A by its declared identity or legacy structural columns, never room-text."""
from html.parser import HTMLParser

def has_layout_a(html: str) -> bool:
    class Identity(HTMLParser):
        found = False
        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            family = a.get('data-package-family', '')
            if (a.get('data-layout') == 'A' or family.startswith('A-')
                    or 'card__col' in a.get('class', '').split()):
                self.found = True
    parser = Identity()
    parser.feed(html)
    return parser.found
